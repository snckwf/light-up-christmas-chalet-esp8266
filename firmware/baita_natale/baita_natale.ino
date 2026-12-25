/*
  ============================================================================
  BAITA DI NATALE - decorazione luminosa con effetti automatici
  Data: 25/12/2026
  Scheda: Wemos D1 mini (ESP8266) - FQBN esp8266:esp8266:d1_mini
  WiFi spento: niente web, MQTT, OTA o credenziali.
  Si accende da sola al buio e si spegne con la luce (fotoresistenza su A0).

  Progetto: https://www.emgi.it (Massimiliano Sandrin, licenza MIT)

  COLLEGAMENTI
    D1 (GPIO5)   SCL del PCA9685 (indirizzo 0x40, VCC 3,3 V, V+ 5 V)
    D2 (GPIO4)   SDA del PCA9685
    D5 (GPIO14)  linea colorata A        -> base BC337, attiva ALTA
    D6 (GPIO12)  linea colorata B        -> base BC337, attiva ALTA
    D7 (GPIO13)  bianchi chioma sinistra -> base BC337, attiva ALTA
    D0 (GPIO16)  bianchi chioma centrale -> base BC337, attiva ALTA
    D8 (GPIO15)  bianchi chioma destra   -> base BC337, attiva ALTA
    A0           fotoresistenza GL5528 verso 3V3; verso GND trimmer 50k + 1k in serie
                 (piu' luce = valore piu' alto, 0-1023)

    PCA9685 (LED tra V+ e uscita: uscita BASSA = LED ACCESO)
      canali 0-6    faretti: giallo, rosso, bianco, giallo, bianco, rosso, giallo
      canali 7-9    LED tremolanti del camino: rosso, giallo, arancio (mai PWM)
      canali 10-15  liberi, sempre spenti

  Solo librerie del core ESP8266 (Wire, ESP8266WiFi).
  ============================================================================
*/

#include <Arduino.h>
#include <ESP8266WiFi.h>
#include <Wire.h>
#include <math.h>

// ============================================================================
//  PARAMETRI REGOLABILI
//  I livelli vanno da 0.0 (spento) a 1.0 (massimo) e sono "visti dall'occhio":
//  la correzione gamma li trasforma poi in PWM (0.5 sembra circa meta' luce).
// ============================================================================

// --- Accensione automatica al buio (fotoresistenza su A0, valori 0-1023) ----
// La sensibilita' si regola con il trimmer: di solito qui non serve cambiare niente.
constexpr int      SOGLIA_BUIO          = 300;    // sotto questo valore e' buio
constexpr int      ISTERESI_LUCE        = 60;     // per spegnere serve almeno questa luce in piu'
constexpr uint32_t CONFERMA_BUIO_MS     = 30000;  // buio di fila prima di accendere
constexpr uint32_t CONFERMA_LUCE_MS     = 60000;  // luce di fila prima di spegnere
constexpr uint32_t SPEGNIMENTO_MS       = 3000;   // durata della dissolvenza finale
constexpr uint32_t ORE_MASSIME          = 0;      // ore di accensione massime per sera (0 = nessun limite);
                                                  // poi riparte solo al buio successivo, dopo aver rivisto la luce
// Riflesso dei propri LED: l'aumento misurato si somma alla soglia di spegnimento
constexpr uint32_t TARATURA_MS          = 10000;  // misura del riflesso dopo questo tempo dall'accensione
constexpr uint32_t SEGUI_RIFLESSO_MS    = 300000; // per i primi 5 minuti segue il caso peggiore degli effetti
constexpr uint32_t FINESTRA_RIFLESSO_MS = 10000;  // conta solo un aumento che dura per tutta la finestra
constexpr int      RIFLESSO_MAX         = 200;    // limite dell'autotaratura
constexpr int      RIFLESSO_MAX_MISURATO = 400;   // limite se il riflesso e' misurato due volte spegnendo i LED
constexpr uint32_t RIVALUTA_MS          = 600000; // luce dubbia per 10 minuti: spegne un attimo e controlla
constexpr uint32_t STATO_SERIALE_MS     = 10000;  // riga con lettura e soglia ogni 10 s

// --- Luminosita' massima per gruppo -----------------------------------------
// (il camino non ha luminosita': i LED tremolanti sono solo accesi o spenti)
constexpr float MAX_COLORI  = 1.00f;   // linee colorate A e B
constexpr float MAX_CHIOME  = 0.85f;   // LED bianchi dentro le chiome
constexpr float MAX_FARETTI = 1.00f;   // faretti dietro le rocce
constexpr float GAMMA       = 2.2f;    // correzione gamma delle sfumature

// --- Linee colorate A/B -----------------------------------------------------
constexpr uint32_t EFFETTO_MIN_MS     = 20000;  // durata minima di un effetto
constexpr uint32_t EFFETTO_MAX_MS     = 40000;  // durata massima di un effetto
constexpr uint32_t DISSOLVENZA_MS     = 1000;   // passaggio tra due effetti
constexpr uint32_t INTERVALLO_LAMPI_MS = 350;   // tempo minimo tra due lampi (mai sotto 334 = 3 al secondo)
constexpr uint32_t QUIETE_LAMPI_MS    = 1000;   // attesa dopo l'ultimo lampo prima di cambiare effetto (mai sotto 1000)
constexpr uint32_t ALTERNATE_MS       = 2500;   // alternate lente: tempo per linea
constexpr uint32_t ALTERNATE_SFUMA_MS = 500;    // alternate lente: sfumatura dello scambio
constexpr uint32_t INCROCIATA_MS      = 7000;   // dissolvenza incrociata: ciclo completo
constexpr uint32_t RESPIRO_COLORI_MS  = 5000;   // respiro insieme: ciclo completo
constexpr float    RESPIRO_COLORI_MIN = 0.15f;  // respiro insieme: livello minimo
constexpr float    FONDO_RAFFICHE     = 0.25f;  // lampeggio a raffiche: luce di fondo
constexpr float    FONDO_SCINTILLIO   = 0.40f;  // scintillio: luce di fondo
constexpr float    FONDO_INSEGUIMENTO = 0.20f;  // inseguimento: luce di fondo
constexpr uint8_t  RAFFICA_LAMPI_MIN  = 4;      // lampi per raffica, minimo
constexpr uint8_t  RAFFICA_LAMPI_MAX  = 7;      // lampi per raffica, massimo
constexpr uint32_t RAFFICA_PAUSA_MIN_MS = 1200; // pausa tra le raffiche, minimo
constexpr uint32_t RAFFICA_PAUSA_MAX_MS = 2500; // pausa tra le raffiche, massimo
constexpr uint32_t SCINTILLA_MAX_MS   = 1100;   // scintillio: attesa massima tra due scintille
constexpr uint32_t PAUSA_COPPIA_MS    = 650;    // inseguimento: attesa tra una coppia e l'altra

// --- Bianchi nelle chiome (sinistra, centrale, destra) ----------------------
constexpr float PERIODO_CHIOMA_MS[3]  = {7000.0f, 9000.0f, 11000.0f};  // periodo medio del respiro
constexpr float VARIAZIONE_PERIODO    = 0.15f;  // il periodo cambia di +/- 15% a ogni ciclo
constexpr float MIN_CHIOME            = 0.25f;  // minimo ancora visibile (frazione del massimo)

// --- Faretti (canali 0-6, da sinistra a destra) -----------------------------
//                                    giallo rosso  bianco giallo bianco rosso  giallo
constexpr float MIN_FARETTO[7]        = {0.20f, 0.20f, 0.15f, 0.20f, 0.15f, 0.20f, 0.20f};
constexpr float SOMMA_MIN_FARETTI     = 2.80f;  // la somma dei 7 livelli non scende mai sotto (massimo 6.0)
constexpr uint32_t FARETTO_SFUMA_MIN_MS = 2000; // durata di una sfumatura
constexpr uint32_t FARETTO_SFUMA_MAX_MS = 8000;
constexpr uint32_t FARETTO_PAUSA_MIN_MS = 500;  // pausa tra due sfumature
constexpr uint32_t FARETTO_PAUSA_MAX_MS = 5000;

// --- Camino (canali 7-9) ----------------------------------------------------
constexpr uint32_t CAMINO_SPENTO_MIN_MS = 200;  // spegnimenti brevi
constexpr uint32_t CAMINO_SPENTO_MAX_MS = 1500;
constexpr uint32_t CAMINO_ACCESO_MIN_MS = 3000; // accensioni lunghe
constexpr uint32_t CAMINO_ACCESO_MAX_MS = 15000;
constexpr uint32_t CAMINO_RIPROVA_MS    = 300;  // se e' l'unico acceso, riprova a spegnersi dopo questo tempo

// --- Sequenza di avvio (ms dall'accensione degli effetti) -------------------
constexpr uint32_t AVVIO_CAMINO_PASSO_MS  = 300;   // un LED del camino ogni 0,3 s, da 0
constexpr uint32_t AVVIO_FARETTI_MS       = 900;   // inizio faretti
constexpr uint32_t AVVIO_FARETTI_PASSO_MS = 150;   // ritardo tra un faretto e il successivo
constexpr uint32_t AVVIO_FARETTI_SFUMA_MS = 700;
constexpr uint32_t AVVIO_CHIOME_MS        = 2000;  // inizio chiome
constexpr uint32_t AVVIO_CHIOME_PASSO_MS  = 300;
constexpr uint32_t AVVIO_CHIOME_SFUMA_MS  = 900;
constexpr uint32_t AVVIO_COLORI_MS        = 3000;  // inizio linee colorate (dissolvenza da spento)
constexpr uint32_t AVVIO_TOTALE_MS        = 4000;  // fine della sequenza

// --- Tecnici ----------------------------------------------------------------
constexpr uint32_t AGGIORNAMENTO_MS   = 15;      // un aggiornamento ogni 15 ms = circa 66 Hz
constexpr uint32_t PCA_RIPROVA_MS     = 5000;    // PCA9685 assente: riprova ogni 5 s
constexpr uint32_t PCA_CONTROLLO_MS   = 1000;    // PCA9685 presente: controllo registri ogni 1 s
constexpr uint8_t  PCA_ERRORI_MAX     = 3;       // errori I2C di fila prima di considerarlo assente
constexpr uint32_t I2C_FREQUENZA_HZ   = 200000;
constexpr uint32_t PWM_PIN_HZ         = 1000;    // PWM dei pin del D1 mini
constexpr int      PWM_PIN_MAX        = 1023;
constexpr uint32_t LETTURA_LUCE_MS    = 103;     // A0 ogni 0,1 s circa; non 100 esatti, per non agganciarsi
                                                 // allo sfarfallio a 100 Hz delle lampade
constexpr uint8_t  CAMPIONI_MEDIA     = 20;      // media mobile di circa 2 s
constexpr uint8_t  CAMPIONI_MINIMI    = 10;      // prima valutazione dopo circa 1 s
constexpr uint32_t ASSESTAMENTO_MS    = 500;     // attesa a LED spenti prima di misurare la stanza

// ============================================================================
//  PIN E CANALI
// ============================================================================
constexpr uint8_t PIN_SCL      = D1;
constexpr uint8_t PIN_SDA      = D2;
constexpr uint8_t PIN_LINEA_A  = D5;
constexpr uint8_t PIN_LINEA_B  = D6;
constexpr uint8_t PIN_CHIOMA_SX = D7;
constexpr uint8_t PIN_CHIOMA_CE = D0;
constexpr uint8_t PIN_CHIOMA_DX = D8;
constexpr uint8_t PIN_LUCE      = A0;

constexpr uint8_t NUM_PIN     = 5;
constexpr uint8_t NUM_CHIOME  = 3;
constexpr uint8_t NUM_FARETTI = 7;
constexpr uint8_t NUM_CAMINO  = 3;
constexpr uint8_t PRIMO_CANALE_CAMINO = 7;
constexpr uint8_t NUM_CANALI  = 16;

// Ordine usato in tutto lo sketch: 0 linea A, 1 linea B, 2-4 chiome sx, centro, dx
constexpr uint8_t PIN_USCITA[NUM_PIN] = {PIN_LINEA_A, PIN_LINEA_B, PIN_CHIOMA_SX, PIN_CHIOMA_CE, PIN_CHIOMA_DX};

// ============================================================================
//  CONTROLLI IN COMPILAZIONE SUI PARAMETRI
// ============================================================================
static_assert(INTERVALLO_LAMPI_MS >= 334, "Massimo 3 lampi al secondo: INTERVALLO_LAMPI_MS deve essere almeno 334");
static_assert(QUIETE_LAMPI_MS >= 1000 && EFFETTO_MAX_MS >= EFFETTO_MIN_MS + QUIETE_LAMPI_MS, "Durata degli effetti o quiete non valide");
static_assert(PAUSA_COPPIA_MS >= INTERVALLO_LAMPI_MS, "PAUSA_COPPIA_MS troppo breve");
static_assert(SCINTILLA_MAX_MS >= INTERVALLO_LAMPI_MS, "SCINTILLA_MAX_MS troppo breve");
static_assert(ALTERNATE_MS >= 1000 && ALTERNATE_SFUMA_MS > 0 && ALTERNATE_SFUMA_MS < ALTERNATE_MS, "Alternate troppo veloci");
static_assert(INCROCIATA_MS >= 1000 && RESPIRO_COLORI_MS >= 1000, "Cicli dei colori troppo veloci");
static_assert(DISSOLVENZA_MS >= 500, "DISSOLVENZA_MS troppo breve");
static_assert(SOMMA_MIN_FARETTI <= 6.0f, "SOMMA_MIN_FARETTI troppo alta: i faretti resterebbero quasi fermi");
static_assert(ISTERESI_LUCE >= 20, "ISTERESI_LUCE troppo piccola: rischio di accensioni e spegnimenti continui");
static_assert(RIFLESSO_MAX <= RIFLESSO_MAX_MISURATO, "RIFLESSO_MAX oltre RIFLESSO_MAX_MISURATO");
static_assert(SOGLIA_BUIO > 0 && SOGLIA_BUIO + ISTERESI_LUCE + RIFLESSO_MAX_MISURATO <= 950, "Soglia di spegnimento irraggiungibile");
static_assert(TARATURA_MS >= AVVIO_TOTALE_MS + CAMPIONI_MEDIA * LETTURA_LUCE_MS, "TARATURA_MS troppo breve");
static_assert(CONFERMA_LUCE_MS >= 60000, "CONFERMA_LUCE_MS deve coprire piu' effetti: almeno 60 s");
static_assert(ORE_MASSIME <= 1000, "ORE_MASSIME troppo grande");
static_assert(LETTURA_LUCE_MS >= 100, "L'ADC non va letto piu' spesso di ogni 100 ms");
static_assert(MAX_COLORI <= 1.0f && MAX_CHIOME <= 1.0f && MAX_FARETTI <= 1.0f, "Le luminosita' vanno da 0 a 1");

// ============================================================================
//  REGISTRI DEL PCA9685
// ============================================================================
constexpr uint8_t PCA_INDIRIZZO    = 0x40;
constexpr uint8_t PCA_MODE1        = 0x00;
constexpr uint8_t PCA_MODE2        = 0x01;
constexpr uint8_t PCA_LED0_ON_L    = 0x06;
constexpr uint8_t PCA_ALL_LED_ON_L = 0xFA;
constexpr uint8_t PCA_PRE_SCALE    = 0xFE;

constexpr uint8_t MODE1_AI    = 0x20;  // incremento automatico del registro
constexpr uint8_t MODE1_SLEEP = 0x10;  // oscillatore fermo
// MODE2: INVRT=1 (bit 4) + OUTDRV=0 (bit 2, open-drain) + OUTNE=01 (alta impedenza se OE e' alto).
// Con INVRT=1 "acceso" nei registri = uscita BASSA = LED ACCESO, "spento" = uscita in alta
// impedenza = LED davvero spento anche con V+ a 5 V e VCC a 3,3 V. Il duty si scrive diretto.
constexpr uint8_t MODE2_VALORE = 0x11;
// Frequenza = 25 MHz / (4096 * (prescaler + 1)) -> 5 = circa 1017 Hz
constexpr uint8_t PRESCALER_1KHZ = 5;
constexpr uint8_t BIT_PIENO = 0x10;    // bit 4 di LEDn_ON_H (pieno ON) o LEDn_OFF_H (pieno OFF)

constexpr uint16_t DUTY_SPENTO = 0;     // -> bit "pieno OFF"
constexpr uint16_t DUTY_PIENO  = 4096;  // -> bit "pieno ON"

// ============================================================================
//  STATO
// ============================================================================
enum Effetto : uint8_t {
  ALTERNATE, INCROCIATA, RAFFICHE, SCINTILLIO, RESPIRO, INSEGUIMENTO, FISSE,
  NUM_EFFETTI
};
const char *const NOME_EFFETTO[NUM_EFFETTI] = {
  "alternate lente", "dissolvenza incrociata", "lampeggio a raffiche", "scintillio",
  "respiro insieme", "inseguimento a coppie", "fisse accese"
};
// Livelli A e B all'istante zero di ogni effetto: sono il punto di arrivo della dissolvenza.
constexpr float LIVELLO_INIZIALE[NUM_EFFETTI][2] = {
  {1.0f, 0.0f},
  {1.0f, 0.0f},
  {FONDO_RAFFICHE, FONDO_RAFFICHE},
  {FONDO_SCINTILLIO, FONDO_SCINTILLIO},
  {1.0f, 1.0f},
  {FONDO_INSEGUIMENTO, FONDO_INSEGUIMENTO},
  {1.0f, 1.0f}
};

enum FaseColori : uint8_t { COLORI_ATTESA, COLORI_DISSOLVENZA, COLORI_EFFETTO };

struct Lampo {
  bool attivo;
  uint32_t inizio;
  uint32_t salita, tenuta, discesa;  // ms
  float picco;
};

struct Colori {
  FaseColori fase;
  uint8_t effetto;
  uint32_t inizioFase;
  uint32_t durata;          // durata dell'effetto in corso
  float livello[2];         // uscita attuale A e B
  float partenza[2];        // livelli congelati all'inizio della dissolvenza
  Lampo lampo[2];
  uint32_t attesaDa;        // riferimento per il prossimo lampo
  uint32_t attesa;          // ms da attendere
  uint8_t lampiRimasti;     // raffiche: lampi ancora da fare
  uint8_t modoRaffica;      // 0 solo A, 1 solo B, 2 insieme, 3 alternati
  uint8_t contaLampi;
};

struct Chioma {
  float fase;               // 0..1 dentro il respiro
  float periodo;            // ms del ciclo in corso
};

struct Faretto {
  float da, a, livello;
  uint32_t inizio, durata;
  bool inPausa;
};

struct LedCamino {
  bool acceso;
  uint32_t inizio, durata;
};

enum StatoBaita : uint8_t {
  VALUTAZIONE,              // corrente appena arrivata: prima media della luce
  SPENTA,                   // giorno: tutto spento, si aspetta il buio
  ACCESA,                   // effetti attivi
  IN_SPEGNIMENTO,           // dissolvenza finale
  VERIFICA                  // LED spenti: si misura la stanza senza il riflesso
};

// Misura da quanto tempo una condizione e' vera di fila
struct Cronometro {
  bool attivo;
  uint32_t da;
};

struct Crepuscolare {
  StatoBaita stato;
  uint32_t inizioStato;
  uint32_t ultimaLettura;
  uint32_t ultimaRiga;
  uint16_t campioni[CAMPIONI_MEDIA];
  uint8_t indice, quanti;
  uint32_t somma;
  Cronometro buio, luce, dubbio;
  bool attendeLuce;         // dopo ORE_MASSIME: prima di riaccendere deve rivedere la luce
  bool verificaDopo;        // a fine dissolvenza controllare se la stanza e' davvero illuminata
  uint32_t inizioSerata;    // per ORE_MASSIME
  int base;                 // media a LED spenti appena prima dell'accensione
  int riflesso;             // aumento dovuto ai propri LED
  bool tarato;
  bool segue;               // sta ancora seguendo il caso peggiore
  uint32_t inizioFinestra;
  int minimoFinestra;
  int riflessoConfermato;   // riflesso misurato davvero spegnendo i LED (resta valido per le sere dopo)
  int primaDelloSpegnimento;
  int cadutaPrecedente;
  uint8_t falsi;            // spegnimenti annullati nella serata perche' la stanza era buia
};

Colori colori;
Crepuscolare luce;
float attenuazione = 1.0f;     // 1 = normale, scende a 0 nella dissolvenza finale
Chioma chiome[NUM_CHIOME];
Faretto faretti[NUM_FARETTI];
LedCamino camino[NUM_CAMINO];

uint32_t ultimoAggiornamento = 0;
uint32_t inizioEffetti = 0;
bool avvioFinito = false;      // evita che la sequenza riparta quando millis() torna a zero

uint32_t ultimoLampo = 0;      // limite dei 3 lampi al secondo, comune a tutte le linee e gli effetti
bool lampoFatto = false;

int pwmPin[NUM_PIN];           // ultimo valore scritto sui pin

bool pcaPresente = false;
uint8_t pcaErrori = 0;
uint32_t pcaUltimoControllo = 0;
uint16_t pcaVoluto[NUM_CANALI];
uint16_t pcaScritto[NUM_CANALI];

// ============================================================================
//  FUNZIONI DI SUPPORTO
// ============================================================================

// Tempo trascorso: la sottrazione senza segno resta giusta anche quando millis()
// torna a zero (ogni 49,7 giorni).
bool trascorsi(uint32_t adesso, uint32_t da, uint32_t durata) {
  return (uint32_t)(adesso - da) >= durata;
}

uint32_t casualeMs(uint32_t minimo, uint32_t massimo) {
  return (uint32_t)random((long)minimo, (long)massimo + 1);
}

float casuale(float minimo, float massimo) {
  return minimo + (massimo - minimo) * ((float)random(10001) / 10000.0f);
}

float limita01(float x) {
  return x < 0.0f ? 0.0f : (x > 1.0f ? 1.0f : x);
}

// Curva morbida 0..1 senza spigoli alle estremita'
float morbida(float x) {
  x = limita01(x);
  return x * x * (3.0f - 2.0f * x);
}

// Da livello visto dall'occhio (0..1) a duty lineare (0..1)
float correggiGamma(float livello) {
  return powf(limita01(livello), GAMMA);
}

// Rampa dell'avvio: 0 prima di "partenza", 1 dopo "partenza + durata"
float rampaAvvio(uint32_t adesso, uint32_t partenza, uint32_t durata) {
  if (avvioFinito) return 1.0f;
  const uint32_t t = adesso - inizioEffetti;
  if (t <= partenza) return 0.0f;
  return morbida((float)(t - partenza) / (float)durata);
}

// ============================================================================
//  PCA9685
// ============================================================================
bool pcaScriviRegistro(uint8_t registro, uint8_t valore) {
  Wire.beginTransmission(PCA_INDIRIZZO);
  Wire.write(registro);
  Wire.write(valore);
  return Wire.endTransmission() == 0;
}

bool pcaLeggiRegistro(uint8_t registro, uint8_t &valore) {
  Wire.beginTransmission(PCA_INDIRIZZO);
  Wire.write(registro);
  if (Wire.endTransmission() != 0) return false;
  if (Wire.requestFrom(PCA_INDIRIZZO, (uint8_t)1) != 1) return false;
  valore = (uint8_t)Wire.read();
  return true;
}

// Mette in coda i 4 byte di un canale (ON_L, ON_H, OFF_L, OFF_H)
void pcaAccodaCanale(uint8_t canale, uint16_t duty) {
  uint16_t on = 0;
  uint16_t off = 0;
  if (duty == DUTY_SPENTO) {
    off = (uint16_t)BIT_PIENO << 8;             // pieno OFF: LED spento del tutto
  } else if (duty >= DUTY_PIENO) {
    on = (uint16_t)BIT_PIENO << 8;              // pieno ON: LED acceso fisso, nessun PWM
  } else {
    on = (uint16_t)canale * 256;                // accensioni sfasate: corrente piu' regolare
    off = (on + duty) & 0x0FFF;
  }
  Wire.write((uint8_t)(on & 0xFF));
  Wire.write((uint8_t)(on >> 8));
  Wire.write((uint8_t)(off & 0xFF));
  Wire.write((uint8_t)(off >> 8));
}

// Scrive tutti i 16 canali in una sola trasmissione (65 byte): cambiano insieme allo STOP
bool pcaScriviCanali() {
  Wire.beginTransmission(PCA_INDIRIZZO);
  Wire.write(PCA_LED0_ON_L);
  for (uint8_t c = 0; c < NUM_CANALI; c++) pcaAccodaCanale(c, pcaVoluto[c]);
  if (Wire.endTransmission() != 0) return false;
  memcpy(pcaScritto, pcaVoluto, sizeof(pcaScritto));
  return true;
}

// Configurazione completa: prima tutti i canali a spento, poi la modalita' delle uscite.
bool pcaConfigura() {
  if (!pcaScriviRegistro(PCA_MODE1, MODE1_AI | MODE1_SLEEP)) return false;

  Wire.beginTransmission(PCA_INDIRIZZO);        // tutti i canali: pieno OFF
  Wire.write(PCA_ALL_LED_ON_L);
  Wire.write((uint8_t)0);
  Wire.write((uint8_t)0);
  Wire.write((uint8_t)0);
  Wire.write(BIT_PIENO);
  if (Wire.endTransmission() != 0) return false;

  if (!pcaScriviRegistro(PCA_MODE2, MODE2_VALORE)) return false;      // da qui i LED sono spenti
  if (!pcaScriviRegistro(PCA_PRE_SCALE, PRESCALER_1KHZ)) return false; // solo con SLEEP=1
  if (!pcaScriviRegistro(PCA_MODE1, MODE1_AI)) return false;           // sveglia
  delayMicroseconds(500);                                              // avvio dell'oscillatore
  return pcaScriviCanali();                                            // stato attuale degli effetti
}

// Vero se il modulo risponde ed e' ancora configurato come vogliamo
bool pcaConfigurazioneIntegra() {
  uint8_t mode1 = 0, mode2 = 0, prescaler = 0;
  if (!pcaLeggiRegistro(PCA_MODE1, mode1)) return false;
  if (!pcaLeggiRegistro(PCA_MODE2, mode2)) return false;
  if (!pcaLeggiRegistro(PCA_PRE_SCALE, prescaler)) return false;
  // il bit 7 (RESTART) puo' restare a 1 dopo una riconfigurazione: non conta
  return (mode1 & 0x7F) == MODE1_AI && mode2 == MODE2_VALORE && prescaler == PRESCALER_1KHZ;
}

void aggiornaPca(uint32_t adesso) {
  if (!pcaPresente) {
    if (!trascorsi(adesso, pcaUltimoControllo, PCA_RIPROVA_MS)) return;
    pcaUltimoControllo = adesso;
    Wire.status();                              // libera il bus se un disturbo lo ha bloccato
    if (pcaConfigura()) {
      pcaPresente = true;
      pcaErrori = 0;
      Serial.println(F("PCA9685 trovato e configurato"));
    }
    return;
  }

  bool ok = true;
  if (trascorsi(adesso, pcaUltimoControllo, PCA_CONTROLLO_MS)) {
    pcaUltimoControllo = adesso;
    if (pcaConfigurazioneIntegra()) {
      ok = pcaScriviCanali();                   // riscrive tutto: corregge eventuali registri alterati
    } else {
      ok = pcaConfigura();
      if (ok) Serial.println(F("PCA9685 riconfigurato dopo un disturbo"));
    }
  } else if (memcmp(pcaVoluto, pcaScritto, sizeof(pcaVoluto)) != 0) {
    ok = pcaScriviCanali();
  } else {
    return;
  }

  if (ok) {
    pcaErrori = 0;
  } else if (++pcaErrori >= PCA_ERRORI_MAX) {
    pcaPresente = false;
    pcaUltimoControllo = adesso;
    Serial.println(F("PCA9685 non risponde: riprovo ogni 5 s"));
  }
}

// ============================================================================
//  USCITE SUI PIN (linee colorate e chiome)
// ============================================================================
void scriviPin(uint8_t indice, float livello) {
  int valore = (int)lroundf(correggiGamma(livello) * (float)PWM_PIN_MAX);
  if (valore < 3) valore = 0;                   // impulsi troppo corti per il PWM software
  if (valore == pwmPin[indice]) return;
  pwmPin[indice] = valore;
  analogWrite(PIN_USCITA[indice], valore);
}

// ============================================================================
//  LINEE COLORATE A E B
// ============================================================================

// Fa partire un lampo solo se dall'ultimo (di qualsiasi linea o effetto) e' passato
// abbastanza tempo: e' il punto unico che garantisce il massimo di 3 lampi al secondo.
// linee: bit 0 = A, bit 1 = B
bool lanciaLampo(uint32_t adesso, uint8_t linee, uint32_t salita, uint32_t tenuta, uint32_t discesa, float picco) {
  if (lampoFatto && !trascorsi(adesso, ultimoLampo, INTERVALLO_LAMPI_MS)) return false;
  ultimoLampo = adesso;
  lampoFatto = true;
  for (uint8_t i = 0; i < 2; i++) {
    if (linee & (1 << i)) colori.lampo[i] = {true, adesso, salita, tenuta, discesa, picco};
  }
  return true;
}

// Livello di una linea con il suo eventuale lampo sopra la luce di fondo
float livelloLampo(uint32_t adesso, uint8_t linea, float fondo) {
  Lampo &l = colori.lampo[linea];
  if (!l.attivo) return fondo;
  uint32_t t = adesso - l.inizio;
  float forza;
  if (t < l.salita) {
    forza = (float)t / (float)l.salita;
  } else if ((t -= l.salita) < l.tenuta) {
    forza = 1.0f;
  } else if ((t -= l.tenuta) < l.discesa) {
    forza = 1.0f - (float)t / (float)l.discesa;
  } else {
    l.attivo = false;
    forza = 0.0f;
  }
  return fondo + (l.picco - fondo) * forza;
}

void nuovaRaffica() {
  colori.lampiRimasti = (uint8_t)random(RAFFICA_LAMPI_MIN, RAFFICA_LAMPI_MAX + 1);
  colori.modoRaffica = (uint8_t)random(4);
}

void attendiLampo(uint32_t adesso, uint32_t ms) {
  colori.attesaDa = adesso;
  colori.attesa = ms;
}

// Sceglie un effetto diverso dal precedente e avvia la dissolvenza
void iniziaDissolvenza(uint32_t adesso) {
  uint8_t nuovo;
  if (colori.effetto >= NUM_EFFETTI) {          // primo effetto dopo l'accensione della corrente
    nuovo = (uint8_t)random(NUM_EFFETTI);
  } else {
    nuovo = (uint8_t)random(NUM_EFFETTI - 1);
    if (nuovo >= colori.effetto) nuovo++;
  }
  colori.effetto = nuovo;
  colori.partenza[0] = colori.livello[0];
  colori.partenza[1] = colori.livello[1];
  colori.fase = COLORI_DISSOLVENZA;
  colori.inizioFase = adesso;
  Serial.print(F("Effetto colori: "));
  Serial.println(NOME_EFFETTO[nuovo]);
}

void iniziaEffetto(uint32_t adesso) {
  colori.fase = COLORI_EFFETTO;
  colori.inizioFase = adesso;
  colori.durata = casualeMs(EFFETTO_MIN_MS, EFFETTO_MAX_MS - QUIETE_LAMPI_MS);  // la quiete finale resta nel massimo
  colori.lampo[0].attivo = false;
  colori.lampo[1].attivo = false;
  colori.contaLampi = 0;
  nuovaRaffica();
  attendiLampo(adesso, INTERVALLO_LAMPI_MS);
}

void calcolaEffetto(uint32_t adesso) {
  const uint32_t t = adesso - colori.inizioFase;
  const bool lampoDovuto = t < colori.durata && trascorsi(adesso, colori.attesaDa, colori.attesa);
  float &a = colori.livello[0];
  float &b = colori.livello[1];

  switch (colori.effetto) {
    case ALTERNATE: {
      // Ogni ALTERNATE_MS le linee si scambiano; lo scambio e' nell'ultima parte del passo
      const uint32_t passo = t / ALTERNATE_MS;
      const uint32_t nelPasso = t % ALTERNATE_MS;
      const uint32_t inizioScambio = ALTERNATE_MS - ALTERNATE_SFUMA_MS;
      float x = 0.0f;
      if (nelPasso > inizioScambio) x = morbida((float)(nelPasso - inizioScambio) / (float)ALTERNATE_SFUMA_MS);
      if (passo & 1) x = 1.0f - x;
      a = 1.0f - x;
      b = x;
      break;
    }

    case INCROCIATA: {
      const float angolo = (float)(t % INCROCIATA_MS) / (float)INCROCIATA_MS * TWO_PI;
      a = 0.5f + 0.5f * cosf(angolo);
      b = 1.0f - a;
      break;
    }

    case RAFFICHE:
      if (lampoDovuto) {
        uint8_t linee;
        switch (colori.modoRaffica) {
          case 0:  linee = 1; break;
          case 1:  linee = 2; break;
          case 2:  linee = 3; break;
          default: linee = (colori.contaLampi & 1) ? 2 : 1; break;
        }
        if (lanciaLampo(adesso, linee, 30, 110, 80, 1.0f)) {
          colori.contaLampi++;
          if (--colori.lampiRimasti == 0) {
            nuovaRaffica();
            attendiLampo(adesso, casualeMs(RAFFICA_PAUSA_MIN_MS, RAFFICA_PAUSA_MAX_MS));
          } else {
            attendiLampo(adesso, INTERVALLO_LAMPI_MS);
          }
        }
      }
      a = livelloLampo(adesso, 0, FONDO_RAFFICHE);
      b = livelloLampo(adesso, 1, FONDO_RAFFICHE);
      break;

    case SCINTILLIO:
      if (lampoDovuto && lanciaLampo(adesso, (uint8_t)(1 << random(2)), 30, 20, 270, casuale(0.70f, 1.0f))) {
        attendiLampo(adesso, casualeMs(INTERVALLO_LAMPI_MS, SCINTILLA_MAX_MS));
      }
      a = livelloLampo(adesso, 0, FONDO_SCINTILLIO);
      b = livelloLampo(adesso, 1, FONDO_SCINTILLIO);
      break;

    case RESPIRO: {
      const float angolo = (float)(t % RESPIRO_COLORI_MS) / (float)RESPIRO_COLORI_MS * TWO_PI;
      a = RESPIRO_COLORI_MIN + (1.0f - RESPIRO_COLORI_MIN) * (0.5f + 0.5f * cosf(angolo));
      b = a;
      break;
    }

    case INSEGUIMENTO:
      // due lampi su A, due su B, e cosi' via
      if (lampoDovuto && lanciaLampo(adesso, (colori.contaLampi & 2) ? 2 : 1, 30, 120, 100, 1.0f)) {
        colori.contaLampi++;
        attendiLampo(adesso, (colori.contaLampi & 1) ? INTERVALLO_LAMPI_MS : PAUSA_COPPIA_MS);
      }
      a = livelloLampo(adesso, 0, FONDO_INSEGUIMENTO);
      b = livelloLampo(adesso, 1, FONDO_INSEGUIMENTO);
      break;

    case FISSE:
    default:
      a = 1.0f;
      b = 1.0f;
      break;
  }
}

void aggiornaColori(uint32_t adesso) {
  switch (colori.fase) {
    case COLORI_ATTESA:
      if (trascorsi(adesso, inizioEffetti, AVVIO_COLORI_MS)) iniziaDissolvenza(adesso);
      break;

    case COLORI_DISSOLVENZA: {
      // Dai livelli congelati del vecchio effetto a quelli iniziali del nuovo:
      // durante il passaggio non ci sono lampi
      const float x = morbida((float)(adesso - colori.inizioFase) / (float)DISSOLVENZA_MS);
      for (uint8_t i = 0; i < 2; i++) {
        const float arrivo = LIVELLO_INIZIALE[colori.effetto][i];
        colori.livello[i] = colori.partenza[i] + (arrivo - colori.partenza[i]) * x;
      }
      if (trascorsi(adesso, colori.inizioFase, DISSOLVENZA_MS)) iniziaEffetto(adesso);
      break;
    }

    case COLORI_EFFETTO:
      // Anche la risalita della dissolvenza conta come un lampo: a effetto scaduto non ne
      // partono altri e si aspetta QUIETE_LAMPI_MS dall'ultimo prima di cambiare
      if (trascorsi(adesso, colori.inizioFase, colori.durata)
          && (!lampoFatto || trascorsi(adesso, ultimoLampo, QUIETE_LAMPI_MS))) {
        iniziaDissolvenza(adesso);
      } else {
        calcolaEffetto(adesso);
      }
      break;
  }
  scriviPin(0, colori.livello[0] * MAX_COLORI * attenuazione);
  scriviPin(1, colori.livello[1] * MAX_COLORI * attenuazione);
}

// ============================================================================
//  BIANCHI NELLE CHIOME
// ============================================================================
float nuovoPeriodoChioma(uint8_t i) {
  return PERIODO_CHIOMA_MS[i] * casuale(1.0f - VARIAZIONE_PERIODO, 1.0f + VARIAZIONE_PERIODO);
}

void aggiornaChiome(uint32_t adesso, uint32_t passati) {
  for (uint8_t i = 0; i < NUM_CHIOME; i++) {
    Chioma &c = chiome[i];
    c.fase += (float)passati / c.periodo;
    if (c.fase >= 1.0f) {                       // nuovo ciclo: si cambia periodo al livello minimo
      c.fase = 0.0f;
      c.periodo = nuovoPeriodoChioma(i);
    }
    const float respiro = 0.5f - 0.5f * cosf(c.fase * TWO_PI);
    const float livello = MIN_CHIOME + (1.0f - MIN_CHIOME) * respiro;
    const float rampa = rampaAvvio(adesso, AVVIO_CHIOME_MS + i * AVVIO_CHIOME_PASSO_MS, AVVIO_CHIOME_SFUMA_MS);
    scriviPin(2 + i, livello * MAX_CHIOME * rampa * attenuazione);
  }
}

// ============================================================================
//  FARETTI
// ============================================================================

// Garanzia sulla somma: ogni faretto si muove sempre tra livello attuale e arrivo, quindi
// non scende mai sotto il minore dei due. Il nuovo arrivo e' scelto in modo che la somma
// di questi minimi resti sopra SOMMA_MIN_FARETTI in qualsiasi istante futuro.
float scegliArrivoFaretto(uint8_t indice) {
  float sommaAltri = 0.0f;
  for (uint8_t j = 0; j < NUM_FARETTI; j++) {
    if (j != indice) sommaAltri += min(faretti[j].livello, faretti[j].a);
  }
  const float necessario = SOMMA_MIN_FARETTI - sommaAltri;
  return limita01(max(casuale(MIN_FARETTO[indice], 1.0f), necessario));
}

void aggiornaFaretti(uint32_t adesso) {
  for (uint8_t i = 0; i < NUM_FARETTI; i++) {
    Faretto &f = faretti[i];
    if (trascorsi(adesso, f.inizio, f.durata)) {
      if (f.inPausa) {
        f.da = f.livello;
        f.a = scegliArrivoFaretto(i);
        f.durata = casualeMs(FARETTO_SFUMA_MIN_MS, FARETTO_SFUMA_MAX_MS);
      } else {
        f.livello = f.a;
        f.durata = casualeMs(FARETTO_PAUSA_MIN_MS, FARETTO_PAUSA_MAX_MS);
      }
      f.inPausa = !f.inPausa;
      f.inizio = adesso;
    } else if (!f.inPausa) {
      f.livello = f.da + (f.a - f.da) * morbida((float)(adesso - f.inizio) / (float)f.durata);
    }
    const float rampa = rampaAvvio(adesso, AVVIO_FARETTI_MS + i * AVVIO_FARETTI_PASSO_MS, AVVIO_FARETTI_SFUMA_MS);
    const long duty = lroundf(correggiGamma(f.livello * MAX_FARETTI * rampa * attenuazione) * (float)DUTY_PIENO);
    pcaVoluto[i] = (uint16_t)constrain(duty, (long)DUTY_SPENTO, (long)DUTY_PIENO);
  }
}

// ============================================================================
//  CAMINO (LED tremolanti: solo pieno acceso o pieno spento)
// ============================================================================
bool altroCaminoAcceso(uint8_t indice) {
  for (uint8_t j = 0; j < NUM_CAMINO; j++) {
    if (j != indice && camino[j].acceso) return true;
  }
  return false;
}

void aggiornaCamino(uint32_t adesso) {
  for (uint8_t i = 0; i < NUM_CAMINO; i++) {
    LedCamino &l = camino[i];
    if (trascorsi(adesso, l.inizio, l.durata)) {
      l.inizio = adesso;
      if (!l.acceso) {
        l.acceso = true;
        l.durata = casualeMs(CAMINO_ACCESO_MIN_MS, CAMINO_ACCESO_MAX_MS);
      } else if (altroCaminoAcceso(i)) {
        l.acceso = false;
        l.durata = casualeMs(CAMINO_SPENTO_MIN_MS, CAMINO_SPENTO_MAX_MS);
      } else {
        l.durata = CAMINO_RIPROVA_MS;           // e' l'unico acceso: resta acceso e riprova dopo
      }
    }
    // Nella dissolvenza finale il camino non si puo' sfumare: i LED si spengono uno alla volta
    const bool permesso = attenuazione * NUM_CAMINO > (float)i;
    pcaVoluto[PRIMO_CANALE_CAMINO + i] = (l.acceso && permesso) ? DUTY_PIENO : DUTY_SPENTO;
  }
}

// ============================================================================
//  AVVIO
// ============================================================================
void preparaEffetti(uint32_t adesso) {
  inizioEffetti = adesso;
  ultimoAggiornamento = adesso;
  avvioFinito = false;

  attenuazione = 1.0f;

  colori.fase = COLORI_ATTESA;                  // linee spente fino al loro turno
  colori.livello[0] = 0.0f;
  colori.livello[1] = 0.0f;

  for (uint8_t i = 0; i < NUM_CHIOME; i++) {
    chiome[i].fase = casuale(0.0f, 0.99f);
    chiome[i].periodo = nuovoPeriodoChioma(i);
  }

  for (uint8_t i = 0; i < NUM_FARETTI; i++) {   // livelli di partenza gia' sopra la somma minima
    Faretto &f = faretti[i];
    f.livello = casuale(max(MIN_FARETTO[i], SOMMA_MIN_FARETTI / NUM_FARETTI), 1.0f);
    f.da = f.livello;
    f.a = f.livello;
    f.inPausa = true;
    f.inizio = adesso;
    f.durata = AVVIO_FARETTI_MS + i * AVVIO_FARETTI_PASSO_MS + AVVIO_FARETTI_SFUMA_MS
               + casualeMs(FARETTO_PAUSA_MIN_MS, FARETTO_PAUSA_MAX_MS);
  }

  for (uint8_t i = 0; i < NUM_CAMINO; i++) {    // si accendono uno dopo l'altro
    camino[i].acceso = false;
    camino[i].inizio = adesso;
    camino[i].durata = i * AVVIO_CAMINO_PASSO_MS;
  }
}

// Tutto davvero spento: pin a 0 e canali del PCA9685 a pieno OFF
void spegniUscite() {
  for (uint8_t i = 0; i < NUM_PIN; i++) scriviPin(i, 0.0f);
  for (uint8_t c = 0; c < NUM_CANALI; c++) pcaVoluto[c] = DUTY_SPENTO;
}

// ============================================================================
//  ACCENSIONE AUTOMATICA AL BUIO
// ============================================================================

// Vero quando la condizione resta vera di fila per "durata"
bool confermato(Cronometro &c, bool condizione, uint32_t adesso, uint32_t durata) {
  if (!condizione) {
    c.attivo = false;
    return false;
  }
  if (!c.attivo) {
    c.attivo = true;
    c.da = adesso;
  }
  return trascorsi(adesso, c.da, durata);
}

void azzeraMedia() {
  luce.indice = 0;
  luce.quanti = 0;
  luce.somma = 0;
}

void aggiungiLettura(uint16_t valore) {
  if (luce.quanti == CAMPIONI_MEDIA) {
    luce.somma -= luce.campioni[luce.indice];
  } else {
    luce.quanti++;
  }
  luce.campioni[luce.indice] = valore;
  luce.somma += valore;
  luce.indice = (uint8_t)((luce.indice + 1) % CAMPIONI_MEDIA);
}

int mediaLuce() {
  return luce.quanti ? (int)(luce.somma / luce.quanti) : 0;
}

int sogliaSpegnimento() {
  return SOGLIA_BUIO + ISTERESI_LUCE + luce.riflesso;
}

void cambiaStato(uint32_t adesso, StatoBaita nuovo, const __FlashStringHelper *motivo) {
  luce.stato = nuovo;
  luce.inizioStato = adesso;
  luce.buio.attivo = false;
  luce.luce.attivo = false;
  luce.dubbio.attivo = false;
  Serial.print(F("Stato: "));
  Serial.print(motivo);
  Serial.print(F(" (luce "));
  Serial.print(mediaLuce());
  Serial.println(F(")"));
}

// Accensione di una nuova serata: la media attuale e' presa a LED spenti
void accendi(uint32_t adesso, const __FlashStringHelper *motivo) {
  luce.base = mediaLuce();
  luce.riflesso = 0;
  luce.tarato = false;
  luce.segue = true;
  luce.falsi = 0;
  luce.inizioSerata = adesso;
  cambiaStato(adesso, ACCESA, motivo);
  preparaEffetti(adesso);
}

void spegni(uint32_t adesso, bool verifica, const __FlashStringHelper *motivo) {
  luce.primaDelloSpegnimento = mediaLuce();
  luce.verificaDopo = verifica;
  cambiaStato(adesso, IN_SPEGNIMENTO, motivo);
}

// Dopo circa 10 s misura il riflesso, poi per qualche minuto ne segue il caso peggiore.
void aggiornaRiflesso(uint32_t adesso, int media) {
  if (!luce.tarato) {
    luce.tarato = true;
    luce.riflesso = constrain(media - luce.base, 0, RIFLESSO_MAX);
    luce.inizioFinestra = adesso;
    luce.minimoFinestra = media;
    Serial.print(F("Riflesso dei LED: "));
    Serial.println(luce.riflesso);
    return;
  }
  if (!luce.segue) return;
  // Si usa il minimo della finestra, cosi' una luce accesa nella stanza non viene inseguita
  // mentre la media sale; oltre la soglia di spegnimento si tratta di luce vera e non si impara.
  luce.minimoFinestra = min(luce.minimoFinestra, media);
  if (trascorsi(adesso, luce.inizioFinestra, FINESTRA_RIFLESSO_MS)) {
    if (luce.minimoFinestra <= sogliaSpegnimento()) {
      luce.riflesso = max(luce.riflesso, min(luce.minimoFinestra - luce.base, RIFLESSO_MAX));
    }
    luce.inizioFinestra = adesso;
    luce.minimoFinestra = media;
  }
  if (trascorsi(adesso, luce.inizioStato, SEGUI_RIFLESSO_MS)) luce.segue = false;
}

void valutaAccesa(uint32_t adesso, int media) {
  if (ORE_MASSIME > 0 && trascorsi(adesso, luce.inizioSerata, ORE_MASSIME * 3600000UL)) {
    luce.attendeLuce = true;
    spegni(adesso, false, F("raggiunte le ore massime, spegnimento"));
    return;
  }
  if (!trascorsi(adesso, luce.inizioStato, TARATURA_MS)) return;
  aggiornaRiflesso(adesso, media);

  // Dopo due spegnimenti annullati nella stessa sera l'attesa raddoppia ogni volta (massimo 64 minuti):
  // anche con un riflesso fortissimo la baita non puo' continuare ad accendersi e spegnersi.
  const uint8_t raddoppi = luce.falsi > 1 ? min((int)luce.falsi - 1, 6) : 0;
  if (confermato(luce.luce, media > sogliaSpegnimento(), adesso, CONFERMA_LUCE_MS << raddoppi)) {
    spegni(adesso, true, F("luce nella stanza, spegnimento"));
    return;
  }

  // Zona dubbia: sembra riflesso, ma non e' mai stato misurato cosi' alto a LED spenti. Puo' essere
  // una lampada accesa proprio durante la taratura: dopo un po' si spegne un attimo e si controlla.
  const bool riflessoDubbio = luce.riflesso > luce.riflessoConfermato + ISTERESI_LUCE / 3;
  const bool zonaDubbia = riflessoDubbio && media > SOGLIA_BUIO + ISTERESI_LUCE;
  if (confermato(luce.dubbio, zonaDubbia, adesso, RIVALUTA_MS << min((int)luce.falsi, 4))) {
    spegni(adesso, true, F("riflesso dubbio, controllo a LED spenti"));
  }
}

// LED spenti da poco: la media ora e' solo la luce della stanza
void valutaVerifica(uint32_t adesso, int media) {
  if (media > SOGLIA_BUIO + ISTERESI_LUCE) {
    cambiaStato(adesso, SPENTA, F("spenta, la stanza e' illuminata"));
    return;
  }
  // La stanza e' buia: la luce vista era il riflesso dei LED (o qualcuno ha appena spento la
  // lampada). La caduta misurata e' il riflesso vero; oltre RIFLESSO_MAX deve ripetersi due volte.
  const int caduta = constrain(luce.primaDelloSpegnimento - media, 0, RIFLESSO_MAX_MISURATO);
  luce.riflesso = luce.falsi == 0 ? min(caduta, RIFLESSO_MAX)
                                  : max(min(caduta, RIFLESSO_MAX), min(caduta, luce.cadutaPrecedente));
  luce.cadutaPrecedente = caduta;
  luce.riflessoConfermato = max(luce.riflessoConfermato, luce.riflesso);
  if (luce.falsi < 255) luce.falsi++;
  luce.base = media;
  luce.tarato = true;
  luce.segue = false;
  cambiaStato(adesso, ACCESA, F("stanza buia, era il riflesso dei LED: riaccesa"));
  preparaEffetti(adesso);
}

void stampaLuce(uint32_t adesso, int media) {
  if (!trascorsi(adesso, luce.ultimaRiga, STATO_SERIALE_MS)) return;
  luce.ultimaRiga = adesso;
  Serial.print(F("Luce "));
  Serial.print(media);
  const bool accesa = luce.stato == ACCESA || luce.stato == IN_SPEGNIMENTO;
  Serial.print(accesa ? F(" | accesa, si spegne sopra ") : F(" | spenta, si accende sotto "));
  Serial.println(accesa ? sogliaSpegnimento() : SOGLIA_BUIO);
}

// Legge A0 circa ogni 100 ms e fa avanzare la macchina a stati
void aggiornaLuce(uint32_t adesso) {
  if (!trascorsi(adesso, luce.ultimaLettura, LETTURA_LUCE_MS)) return;
  luce.ultimaLettura = adesso;
  const uint16_t valore = (uint16_t)analogRead(PIN_LUCE);
  if (luce.stato == VERIFICA && !trascorsi(adesso, luce.inizioStato, ASSESTAMENTO_MS)) return;
  aggiungiLettura(valore);
  if (luce.quanti < CAMPIONI_MINIMI) return;
  const int media = mediaLuce();

  switch (luce.stato) {
    case VALUTAZIONE:
      if (media < SOGLIA_BUIO) {
        accendi(adesso, F("buio all'avvio, accesa"));
      } else {
        cambiaStato(adesso, SPENTA, F("luce all'avvio, resta spenta"));
      }
      break;

    case SPENTA:
      if (luce.attendeLuce) {
        if (confermato(luce.luce, media > SOGLIA_BUIO + ISTERESI_LUCE, adesso, CONFERMA_LUCE_MS)) {
          luce.attendeLuce = false;
          Serial.println(F("Stato: vista la luce, pronta per il prossimo buio"));
        }
      } else if (confermato(luce.buio, media < SOGLIA_BUIO, adesso, CONFERMA_BUIO_MS)) {
        accendi(adesso, F("buio, accesa"));
      }
      break;

    case ACCESA:
      valutaAccesa(adesso, media);
      break;

    case VERIFICA:
      valutaVerifica(adesso, media);
      break;

    case IN_SPEGNIMENTO:                        // la fine della dissolvenza e' gestita da aggiornaEffetti()
      break;
  }
  stampaLuce(adesso, media);
}

// ============================================================================
//  AGGIORNAMENTO DELLE USCITE
// ============================================================================
void aggiornaEffetti(uint32_t adesso, uint32_t passati) {
  if (luce.stato == IN_SPEGNIMENTO) {
    const uint32_t t = adesso - luce.inizioStato;
    attenuazione = 1.0f - morbida((float)t / (float)SPEGNIMENTO_MS);
    if (t >= SPEGNIMENTO_MS) {
      if (luce.verificaDopo) {
        cambiaStato(adesso, VERIFICA, F("LED spenti, controllo la stanza"));
        azzeraMedia();
      } else {
        cambiaStato(adesso, SPENTA, F("spenta"));
      }
    }
  }
  if (luce.stato != ACCESA && luce.stato != IN_SPEGNIMENTO) {
    spegniUscite();
    return;
  }

  if (!avvioFinito && trascorsi(adesso, inizioEffetti, AVVIO_TOTALE_MS)) avvioFinito = true;
  aggiornaCamino(adesso);
  aggiornaFaretti(adesso);
  aggiornaChiome(adesso, passati);
  aggiornaColori(adesso);
}

void setup() {
  // Per prima cosa D0 basso (al reset puo' essere alto), poi tutti gli altri
  digitalWrite(PIN_CHIOMA_CE, LOW);
  pinMode(PIN_CHIOMA_CE, OUTPUT);
  for (uint8_t i = 0; i < NUM_PIN; i++) {
    digitalWrite(PIN_USCITA[i], LOW);
    pinMode(PIN_USCITA[i], OUTPUT);
    pwmPin[i] = 0;
  }

  // Subito dopo il PCA9685: finche' non e' configurato tiene i suoi LED accesi
  Wire.begin(PIN_SDA, PIN_SCL);
  Wire.setClock(I2C_FREQUENZA_HZ);
  for (uint8_t prova = 0; prova < 3 && !pcaPresente; prova++) {
    if (prova > 0) delay(10);
    pcaPresente = pcaConfigura();               // pcaVoluto e' tutto a zero: canali spenti
  }

  // Seme casuale preso prima di spegnere la radio
  uint32_t seme = ESP.random() ^ ESP.getCycleCount();
  for (uint8_t i = 0; i < 8; i++) {
    seme = (seme << 5 | seme >> 27) ^ RANDOM_REG32;
    delayMicroseconds(50);
  }
  randomSeed(seme | 1);                         // zero verrebbe ignorato dal core

  // WiFi spento
  WiFi.persistent(false);
  WiFi.mode(WIFI_OFF);
  WiFi.forceSleepBegin();
  delay(1);

  analogWriteFreq(PWM_PIN_HZ);
  analogWriteRange(PWM_PIN_MAX);

  Serial.begin(115200);
  Serial.println();
  Serial.println(F("Baita di Natale: avvio"));
  Serial.println(pcaPresente ? F("PCA9685 trovato e configurato") : F("PCA9685 non trovato: riprovo ogni 5 s"));

  const uint32_t adesso = millis();
  pcaUltimoControllo = adesso;
  ultimoAggiornamento = adesso;
  colori.effetto = NUM_EFFETTI;                 // nessun effetto precedente
  luce.stato = VALUTAZIONE;                     // resta tutto spento fino alla prima media di A0
  luce.inizioStato = adesso;
  luce.ultimaLettura = adesso;
  luce.ultimaRiga = adesso;
}

void loop() {
  const uint32_t adesso = millis();
  aggiornaLuce(adesso);

  const uint32_t passati = adesso - ultimoAggiornamento;
  if (passati < AGGIORNAMENTO_MS) {
    delay(1);                                   // lascia riposare la CPU
    return;
  }
  ultimoAggiornamento = adesso;

  aggiornaEffetti(adesso, passati);
  aggiornaPca(adesso);                          // anche di giorno: il modulo resta configurato e spento
}
