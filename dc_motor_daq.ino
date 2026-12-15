/*
 * Akuisisi Data Kecepatan Sudut (Rotary Encoder) dan Tegangan/Arus Motor DC
 * Target: Arduino Uno / Nano
 *
 * Pinout default:
 *   D2  -> Kanal A Rotary Encoder (External Interrupt 0)
 *   D3  -> Kanal B Rotary Encoder (opsional untuk deteksi arah)
 *   D9  -> PWM ke Driver Motor (MOSFET / L298N ENA)
 *   A0  -> Pembagi tegangan terminal motor V_a (rasio R1+R2 / R2, misal 3.0)
 *   A1  -> Keluaran sensor arus (misal ACS712-05B: sensitivitas 185 mV/A, V_offset ~ 2.5 V)
 *
 * Keluaran Serial CSV (115200 baud):
 *   duty_pct,va_volt,ia_amp,rpm
 */

const uint8_t PIN_ENC_A = 2;
const uint8_t PIN_PWM   = 9;
const uint8_t PIN_VA    = A0;
const uint8_t PIN_IA    = A1;

const float ENCODER_PPR       = 200.0f;  // Pulsa per putaran (ubah sesuai encoder)
const float EDGE_FACTOR       = 2.0f;    // CHANGE pada kanal A = 2 tepi per pulsa
const float VREF_ARDUINO      = 5.0f;
const float DIVIDER_RATIO     = 3.0f;    // Faktor pembagi tegangan (misal 20k / 10k)
const float ACS_ZERO_V        = 2.50f;   // Tegangan nol ACS712 (kalibrasi saat motor mati)
const float ACS_SENS_V_PER_A  = 0.185f;  // 0.185 V/A untuk varian 5 A

const unsigned long SAMPLE_WINDOW_MS = 50;
const int DUTY_LEVELS[] = {25, 50, 75, 100};
const int NUM_LEVELS    = 4;
const int SAMPLES_PER_LEVEL = 10;

volatile unsigned long pulseCount = 0;

void encoderISR() {
  pulseCount++;
}

float readAverageVoltage(uint8_t pin, int nSamples) {
  long sum = 0;
  for (int i = 0; i < nSamples; i++) {
    sum += analogRead(pin);
    delayMicroseconds(200);
  }
  float adcAvg = (float)sum / (float)nSamples;
  return (adcAvg / 1023.0f) * VREF_ARDUINO;
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_ENC_A, INPUT_PULLUP);
  pinMode(PIN_PWM, OUTPUT);
  attachInterrupt(digitalPinToInterrupt(PIN_ENC_A), encoderISR, CHANGE);

  Serial.println("duty_pct,va_volt,ia_amp,rpm");
  delay(1000);
}

void loop() {
  for (int idx = 0; idx < NUM_LEVELS; idx++) {
    int dutyPct = DUTY_LEVELS[idx];
    int pwmVal = map(dutyPct, 0, 100, 0, 255);
    analogWrite(PIN_PWM, pwmVal);

    // Tunggu hingga rotor mencapai kondisi tunak (~1 detik)
    delay(1000);

    for (int s = 0; s < SAMPLES_PER_LEVEL; s++) {
      noInterrupts();
      pulseCount = 0;
      interrupts();

      unsigned long tStart = millis();
      delay(SAMPLE_WINDOW_MS);
      unsigned long elapsedMs = millis() - tStart;

      noInterrupts();
      unsigned long pulses = pulseCount;
      interrupts();

      float vaVolt = readAverageVoltage(PIN_VA, 16) * DIVIDER_RATIO;
      float vIa    = readAverageVoltage(PIN_IA, 16);
      float iaAmp  = (vIa - ACS_ZERO_V) / ACS_SENS_V_PER_A;

      float revPerSec = ((float)pulses / (ENCODER_PPR * EDGE_FACTOR)) / ((float)elapsedMs / 1000.0f);
      float rpm = revPerSec * 60.0f;

      Serial.print(dutyPct);
      Serial.print(",");
      Serial.print(vaVolt, 3);
      Serial.print(",");
      Serial.print(iaAmp, 3);
      Serial.print(",");
      Serial.println(rpm, 2);
    }
  }

  // Hentikan motor setelah satu siklus pengujian selesai
  analogWrite(PIN_PWM, 0);
  while (true) {
    delay(1000);
  }
}
