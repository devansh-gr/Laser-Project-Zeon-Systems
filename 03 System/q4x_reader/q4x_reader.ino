// Q4X laser distance sensor reader
// Gray wire (0-10V analog out) -> 10k/10k voltage divider -> 0-5V -> A0
// Reads A0 at 100 Hz and prints CSV: timestamp_ms,voltage,raw_adc

const int SENSOR_PIN = A0;
const unsigned long PERIOD_MS = 10;   // 100 Hz

// Divider halves the 0-10V output to 0-5V, so the ADC's 5V full scale
// maps back to the sensor's original 0-10V range.
const float ADC_TO_VOLTS = 10.0 / 1023.0;

unsigned long next_read = 0;

void setup() {
  Serial.begin(115200);
  analogReference(DEFAULT);   // 5V reference
  Serial.println("timestamp_ms,voltage,raw_adc");
}

void loop() {
  unsigned long now = millis();
  if (now < next_read) return;
  next_read = now + PERIOD_MS;

  int raw = analogRead(SENSOR_PIN);
  float voltage = raw * ADC_TO_VOLTS;

  Serial.print(now);
  Serial.print(',');
  Serial.print(voltage, 4);
  Serial.print(',');
  Serial.println(raw);
}
