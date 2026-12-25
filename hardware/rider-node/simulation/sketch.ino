// Made by make_sketch.py from ../firmware. Do not edit here.
// PathChinh rider node. ESP32 + MPU6050 + GPS.
// Notes where a two-wheeler moved sideways (swerve) or hit something (jolt), stores the ride, sends it
// to the hub when parked, and warns the rider only at places an engineer has confirmed.
//
// Serial, 115200 baud:  t self-test   b bench ride on/off   d add one invented dodge to a bench ride
//                      p print the stored ride   u upload now
// BOOT button:          press for a bench ride, hold 2 s to upload

#include <HTTPClient.h>
#include <LittleFS.h>
#include <TinyGPSPlus.h>
#include <WebServer.h>
#include <WiFi.h>
#include <Wire.h>
#define NODE_NAME "wokwi-01"               // One name per rider's node. The hub counts each node once.
#define WIFI_SSID "Wokwi-GUEST"                    // Leave empty to use only the node's own hotspot
#define WIFI_PASSWORD ""
#define HOTSPOT_PASSWORD "change-me-8+"   // At least 8 characters
#define HUB_URL ""                        // For example http://192.168.1.20:8080
#define HUB_TOKEN ""                      // The token the hub printed when it started

// Sideways-shift estimator for a two-wheeler. Portable C++11, no Arduino calls, no heap.
// The ESP32 firmware and the PC tests in ../../host-tests compile this same file.
//
// Idea: to move sideways a rider turns the bike slightly out and then back. Heading times speed,
// added up over the move, is the sideways distance. We keep the same 60 cm rule as the camera path.
// We fit the heading with the shape of one side-step (a half-sine bump) at several durations and only
// accept a good fit that ends in the direction it started. The fit finds the move; the distance is measured
// directly from the heading. The node stays silent while the road bends.
//
// Mounting: board flat, X forward, Y left, Z up. Feed one sample every SwerveEstimator::DT seconds.
#include <math.h>
#include <stdint.h>

struct RoadEvent {
  enum Kind : uint8_t { NONE, SWERVE, JOLT };
  Kind kind;
  float value;       // SWERVE: metres, left positive. JOLT: peak m/s^2 away from 1 g.
  float seconds_ago; // How long before this sample the event was centred.
};

class SwerveEstimator {
public:
  static constexpr float DT = 0.02f; // 50 Hz
  static constexpr float MIN_SHIFT_M = 0.60f;
  static constexpr float MIN_SPEED = 4.0f; // m/s. Slower than this, normal balancing looks like a swerve.
  static constexpr float JOLT_MS2 = 9.0f;
  static constexpr float SAME_DIRECTION = 0.40f; // m/s of sideways speed allowed between start and end
  static constexpr float MIN_FIT = 0.93f;        // share of the heading movement the side-step must explain

  void reset() { *this = SwerveEstimator(); }

  // gyro_z in rad/s, accel_z in m/s^2, speed in m/s.
  RoadEvent update(float gyro_z, float accel_z, float speed) {
    RoadEvent out = {RoadEvent::NONE, 0, 0};
    learnBias(gyro_z, speed);

    yaw_[head_] = uprightYaw(gyro_z - bias_, speed);
    speed_[head_] = speed;
    head_ = (head_ + 1) % N;
    if (count_ < N) count_++;

    if (quiet_swerve_ > 0) quiet_swerve_--;
    Fit fit = {0, 0, 0};
    if (speed >= MIN_SPEED && quiet_swerve_ == 0) fit = bestFit();
    shift_ = fit.shift;
    const bool found = fabsf(fit.shift) >= 0.5f * MIN_SHIFT_M;
    best_.centre += DT;
    if (found && fit.shift * best_.shift >= 0) {
      if (fit.strength > best_.strength) best_ = fit;
      idle_ = 0;
    } else if (best_.shift != 0 && (found || ++idle_ > STEPS(0.4f))) {
      // The move is over, or the bike is already coming back. Judge the strongest fit.
      const Fit done = best_;
      best_ = fit;
      idle_ = 0;
      if (fabsf(done.shift) >= MIN_SHIFT_M) {
        best_.shift = best_.strength = 0;
        quiet_swerve_ = STEPS(3.0f); // The move back is the same event.
        out.kind = RoadEvent::SWERVE;
        out.value = done.shift;
        out.seconds_ago = done.centre;
        return out;
      }
    }

    // Jolt: the wheel did hit something.
    if (quiet_jolt_ > 0) quiet_jolt_--;
    const float bump = fabsf(accel_z - G);
    if (bump >= JOLT_MS2 && quiet_jolt_ == 0) {
      quiet_jolt_ = STEPS(1.0f);
      out.kind = RoadEvent::JOLT;
      out.value = bump;
    }
    return out;
  }

  float shift() const { return shift_; }              // Current estimate, metres
  float biasDps() const { return bias_ * 57.29578f; } // Learned gyro offset

private:
  static constexpr float G = 9.80665f;
  static constexpr int N = 275; // 5.5 s
  static constexpr int STEPS(float s) { return (int)(s / DT + 0.5f); }

  float yaw_[N] = {0}, speed_[N] = {0};
  int head_ = 0, count_ = 0, idle_ = 0, quiet_swerve_ = 0, quiet_jolt_ = 0;
  float bias_ = 0, shift_ = 0;
  struct Fit { float shift, strength, centre; }; // metres, fit energy, age in seconds
  Fit best_ = {0, 0, 0};
  int parked_ = 0;
  float low_ = 0, high_ = 0, sum_ = 0;

  // The gyro reads a small constant even when still. Take the mean of each quiet parked second,
  // then follow slow temperature drift while riding straight.
  void learnBias(float gz, float speed) {
    if (speed >= 0.5f) {
      parked_ = 0;
      if (speed >= MIN_SPEED && fabsf(gz - bias_) < 0.03f) bias_ += (gz - bias_) * 0.0002f;
      return;
    }
    if (parked_ == 0) low_ = high_ = gz, sum_ = 0;
    if (gz < low_) low_ = gz;
    if (gz > high_) high_ = gz;
    sum_ += gz;
    if (++parked_ == STEPS(1.0f)) {
      if (high_ - low_ < 0.08f) bias_ = sum_ / parked_;
      parked_ = 0;
    }
  }

  // A leaning bike turns the gyro away from vertical, so it under-reads. In a balanced turn the lean
  // follows from speed and turn rate, which gives this correction. Assumes rider and bike lean together.
  static float uprightYaw(float gz, float speed) {
    float k = speed * gz / G;
    if (k > 0.8f) k = 0.8f;
    if (k < -0.8f) k = -0.8f;
    return gz / sqrtf(1 - k * k);
  }

  // Heading added up over the move, measured from the straight running around it. Every rider wanders
  // a little, which tilts a short baseline, so check a longer run-up too and keep the smaller answer.
  static float across(const float *y, int n, int edge, int earlier) {
    const int run_up = earlier < STEPS(1.5f) ? earlier : STEPS(1.5f);
    float before = 0, after = 0, longer = 0, total = 0;
    for (int i = 0; i < edge; i++) before += y[i] / edge, after += y[edge + n + i] / edge;
    for (int i = -run_up; i < edge; i++) longer += y[i] / (edge + run_up);
    for (int i = 0; i < n; i++) total += y[edge + i];
    const float a = total - 0.5f * n * (before + after), b = total - 0.5f * n * (longer + after);
    if (a * b <= 0) return 0;
    return fabsf(a) < fabsf(b) ? a : b;
  }

  static constexpr int EDGE = 15; // 0.3 s of running needed on each side of the move
  static constexpr int SPANS = 7, LONGEST = 190;

  // Side-step shapes, worked out once. Computing sines at every step is too slow for the ESP32.
  struct Shapes {
    int steps[SPANS];
    float bump[SPANS][LONGEST], energy[SPANS], ramp[SPANS];
    Shapes() {
      const float seconds[SPANS] = {0.8f, 1.0f, 1.3f, 1.6f, 2.0f, 2.5f, 3.2f};
      for (int k = 0; k < SPANS; k++) {
        const int n = steps[k] = STEPS(seconds[k]), m = n + 2 * EDGE;
        float mean = 0;
        for (int i = 0; i < m; i++) {
          bump[k][i] = i < EDGE || i >= EDGE + n ? 0.0f : sinf(3.14159265f * (i - EDGE + 0.5f) / n);
          mean += bump[k][i] / m;
        }
        energy[k] = ramp[k] = 0;
        for (int i = 0; i < m; i++) {
          const float t = i - 0.5f * (m - 1);
          bump[k][i] -= mean;
          energy[k] += bump[k][i] * bump[k][i];
          ramp[k] += t * t;
        }
      }
    }
  };

  // Best-fitting side-step that ended about 0.3 s ago.
  Fit bestFit() const {
    static const Shapes shapes;
    float heading[N];
    float h = 0;
    for (int i = 0, j = (head_ - count_ + N) % N; i < count_; i++, j = j + 1 == N ? 0 : j + 1) {
      h += yaw_[j] * DT;
      heading[i] = h;
    }
    Fit best = {0, 0, 0};
    for (int k = 0; k < SPANS; k++) {
      const int n = shapes.steps[k], m = n + 2 * EDGE;
      if (count_ < m) break;
      const float *y = heading + count_ - m, *bump = shapes.bump[k];
      float my = 0, v = 0;
      for (int i = 0, j = (head_ - m + N) % N; i < m; i++, j = j + 1 == N ? 0 : j + 1) {
        my += y[i];
        v += speed_[j];
      }
      my /= m, v /= m;
      // Least squares: heading = level + slope * time + height * bump. The three parts are orthogonal.
      float sby = 0, sty = 0, syy = 0;
      for (int i = 0; i < m; i++) {
        const float d = y[i] - my;
        sby += bump[i] * d, sty += (i - 0.5f * (m - 1)) * d, syy += d * d;
      }
      const float height = sby / shapes.energy[k], slope = sty / shapes.ramp[k];
      const float explained = height * sby;
      if (fabsf(slope) * m * v > SAME_DIRECTION) continue;
      if (explained < MIN_FIT * (syy - slope * sty)) continue;
      if (explained * v * v > best.strength) {
        best.strength = explained * v * v;
        best.shift = across(y, n, EDGE, count_ - m) * v * DT;
        best.centre = 0.5f * m * DT;
      }
    }
    return best;
  }
};

// Same wiring as our earlier IPDS sensor board.
const int PIN_SDA = 21, PIN_SCL = 22, PIN_GPS_IN = 16, PIN_GPS_OUT = 17;
const int PIN_LED = 2, PIN_BUZZER = 25, PIN_BUTTON = 0;

const char *FIRMWARE = "0.1.0";
const char *RIDE = "/ride.csv", *CAUTIONS = "/cautions.csv";
const size_t MAX_RIDE_BYTES = 1000000; // About five hours
const float BENCH_SPEED = 8.0f;        // m/s
const float BENCH_METRES = 850;        // Just past the end of the simulated road
const float WARN_METRES = 80;

struct Sample {
  uint32_t ms;
  int16_t gyro_z, accel_z;
  bool ok;
};
struct Place {
  double lat, lon;
  float last;
};

TinyGPSPlus gps;
WebServer web(80);
SwerveEstimator estimator;
QueueHandle_t samples;
float speed_now = 0;
uint32_t step_us = 0, missed = 0;
uint8_t imu = 0;
bool bench = false, ride_open = false;
uint32_t dodge_start = 0;
uint32_t bench_start = 0, last_fix = 0, parked_since = 0, warn_until = 0, lit_until = 0;
int swerves = 0, jolts = 0, fixes = 0;
float last_swerve = 0;
char last_event[48] = "none yet";
Place places[32];
int place_count = 0;

// ---------- Motion sensor ----------

bool imuWrite(uint8_t reg, uint8_t value) {
  Wire.beginTransmission(imu);
  Wire.write(reg);
  Wire.write(value);
  return Wire.endTransmission() == 0;
}

bool imuRead(uint8_t address, uint8_t reg, uint8_t *data, uint8_t n) {
  Wire.beginTransmission(address);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0 || Wire.requestFrom(address, n) != n) return false;
  for (int i = 0; i < n; i++) data[i] = Wire.read();
  return true;
}

bool imuBegin() {
  // 0x69 on our board, because the clock chip there already uses 0x68.
  for (uint8_t address : {0x69, 0x68}) {
    uint8_t id = 0;
    if (!imuRead(address, 0x75, &id, 1) || (id != 0x68 && id != 0x70 && id != 0x72 && id != 0x98)) continue;
    imu = address;
    return imuWrite(0x6B, 0x01)     // Wake up
           && imuWrite(0x1A, 0x04)  // 20 Hz filter removes engine vibration
           && imuWrite(0x1B, 0x08)  // +-500 degrees/s
           && imuWrite(0x1C, 0x08); // +-4 g
  }
  imu = 0;
  return false;
}

// Turn rate, rad/s, of an invented 1 m move to the left over 1.2 s at the bench speed.
float inventedYaw(float t) {
  const float u = t / 1.2f;
  return u > 0 && u < 1 ? (60 * u - 180 * u * u + 120 * u * u * u) / (1.44f * BENCH_SPEED) : 0;
}

// Reads the sensor every 20 ms on its own and queues whole numbers, so WiFi and storage never delay a
// reading. All decimal maths stays in loop(): sharing it between tasks gave corrupt values in simulation.
void motionTask(void *) {
  TickType_t wake = xTaskGetTickCount();
  uint32_t failures = 0;
  for (;;) {
    vTaskDelayUntil(&wake, pdMS_TO_TICKS(20));
    uint8_t d[14];
    Sample x = {(uint32_t)millis(), 0, 0, imu && imuRead(imu, 0x3B, d, 14)};
    if (x.ok) {
      x.accel_z = d[4] << 8 | d[5];
      x.gyro_z = d[12] << 8 | d[13];
    } else if (++failures % 50 == 0) {
      imuBegin(); // Came loose? Try again every second.
    }
    xQueueSend(samples, &x, 0);
  }
}

// ---------- Ride file ----------
// First line: pathchinh-ride,1,<node>,<ride>,<firmware>,<simulated 0/1>
// Then:       fix,<ms>,<lat>,<lon>,<m/s>   swerve,<ms>,<metres, left +>   jolt,<ms>,<m/s^2>

void newRide() {
  File f = LittleFS.open(RIDE, "w");
  ride_open = f && f.printf("pathchinh-ride,1,%s,%08lx,%s,%d\n", NODE_NAME, (unsigned long)esp_random(), FIRMWARE, (int)bench) > 0;
  f.close();
  swerves = jolts = fixes = 0;
}

void addLine(const char *format, ...) {
  if (!ride_open) newRide();
  char line[96];
  va_list args;
  va_start(args, format);
  vsnprintf(line, sizeof line, format, args);
  va_end(args);
  File f = LittleFS.open(RIDE, "a");
  if (f && f.size() < MAX_RIDE_BYTES) f.print(line);
  f.close();
}

void record(uint32_t ms, const RoadEvent &e) {
  if (speed_now < SwerveEstimator::MIN_SPEED) return; // Handling a parked bike
  const bool swerve = e.kind == RoadEvent::SWERVE;
  (swerve ? swerves : jolts)++;
  addLine("%s,%lu,%.2f\n", swerve ? "swerve" : "jolt", (unsigned long)ms, e.value);
  lit_until = millis() + 700;
  if (swerve) {
    last_swerve = e.value;
    snprintf(last_event, sizeof last_event, "%.2f m to the %s", fabsf(e.value), e.value > 0 ? "left" : "right");
  } else {
    snprintf(last_event, sizeof last_event, "jolt %.0f m/s2", e.value);
  }
  Serial.println(last_event);
}

void judge(const Sample &x) {
  if (!x.ok) {
    missed++;
    estimator.reset(); // A gap would look like a turn.
    return;
  }
  float gz = x.gyro_z / 65.5f * 0.0174533f;
  if (bench) gz += inventedYaw((x.ms - dodge_start) / 1000.0f);
  const uint32_t start = micros();
  const RoadEvent e = estimator.update(gz, x.accel_z / 8192.0f * 9.80665f, speed_now);
  step_us = max(step_us, (uint32_t)(micros() - start));
  if (e.kind != RoadEvent::NONE) record(x.ms - (uint32_t)(e.seconds_ago * 1000), e);
}

// ---------- Hub ----------

void loadCautions() {
  place_count = 0;
  File f = LittleFS.open(CAUTIONS, "r");
  while (f && f.available() && place_count < 32) {
    const String line = f.readStringUntil('\n');
    Place p = {0, 0, 1e9};
    if (sscanf(line.c_str(), "%lf,%lf", &p.lat, &p.lon) == 2) places[place_count++] = p;
  }
  f.close();
}

const char *upload() {
  if (!strlen(HUB_URL)) return "no hub address set";
  if (WiFi.status() != WL_CONNECTED) return "not on WiFi";
  HTTPClient http;
  http.setTimeout(8000);
  const char *result = "nothing to send";
  if (ride_open && fixes) {
    File f = LittleFS.open(RIDE, "r");
    http.begin(String(HUB_URL) + "/api/rides");
    http.addHeader("Content-Type", "text/csv");
    http.addHeader("Authorization", "Bearer " HUB_TOKEN);
    const int code = http.sendRequest("POST", &f, f.size());
    f.close();
    http.end();
    if (code < 200 || code > 299) return "hub refused it; ride kept";
    LittleFS.remove(RIDE);
    ride_open = false;
    result = "sent";
  }
  http.begin(String(HUB_URL) + "/api/cautions");
  if (http.GET() == 200) {
    File f = LittleFS.open(CAUTIONS, "w");
    http.writeToStream(&f);
    f.close();
    loadCautions();
  }
  http.end();
  return result;
}

// ---------- Rider warning ----------

void checkPlaces(double lat, double lon) {
  for (int i = 0; i < place_count; i++) {
    const float d = TinyGPSPlus::distanceBetween(lat, lon, places[i].lat, places[i].lon);
    // Warn once, while getting closer. Leaving resets it.
    if (d < WARN_METRES && places[i].last >= WARN_METRES) {
      warn_until = millis() + 1500;
      Serial.printf("CAUTION confirmed place %.0f m ahead\n", d);
    }
    places[i].last = d;
  }
}

// ---------- Status page ----------

void statusJson() {
  char b[420];
  snprintf(b, sizeof b,
           "{\"node\":\"%s\",\"simulated\":%s,\"sensor\":%s,\"speed\":%.1f,\"shift\":%.2f,\"bias\":%.2f,"
           "\"swerves\":%d,\"jolts\":%d,\"fixes\":%d,\"satellites\":%d,\"places\":%d,\"last\":\"%s\",\"step_us\":%lu,\"missed\":%lu}",
           NODE_NAME, bench ? "true" : "false", imu ? "true" : "false", speed_now * 3.6f, last_swerve, estimator.biasDps(), swerves, jolts, fixes,
           (int)gps.satellites.value(), place_count, last_event, (unsigned long)step_us, (unsigned long)missed);
  web.send(200, "application/json", b);
}

const char PAGE[] PROGMEM = R"(<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>PathChinh node</title><style>body{font:18px/1.5 Arial,sans-serif;background:#fbfaf6;color:#18221d;max-width:480px;margin:auto;padding:24px}
h1{font:500 34px Georgia,serif}b{font:500 56px Georgia,serif;color:#115642;display:block}p.s{background:#fbeccd;padding:10px 14px;border-radius:12px}
td{padding:8px 20px 8px 0}a{color:#115642}</style><h1>PathChinh node</h1><p class="s" id="s" hidden>Bench ride. Speed and position are simulated.</p>
<b id="v">–</b>sideways in the last move<table id="t"></table><p><a href="/ride.csv">Download this ride</a></p><script>
const show=d=>{s.hidden=!d.simulated;v.textContent=Math.abs(d.shift).toFixed(2)+' m';t.replaceChildren(...[['Motion sensor',d.sensor?'working':'not found'],
['Speed',d.speed+' km/h'],['Swerves',d.swerves],['Jolts',d.jolts],['Last event',d.last],['Position fixes',d.fixes],['Satellites',d.satellites],
['Confirmed places loaded',d.places]].map(r=>{const e=document.createElement('tr');r.forEach(c=>e.insertCell().textContent=c);return e}))};
setInterval(()=>fetch('/status').then(r=>r.json()).then(show).catch(()=>v.textContent='lost'),400)</script></html>)";

// ---------- Self-test ----------

void selfTest() {
  Serial.printf("motion sensor   %s\n", imu ? "ok" : "NOT FOUND: check SDA 21, SCL 22, 3V3, GND");
  Serial.printf("storage         %s, %u of %u bytes used\n", LittleFS.totalBytes() ? "ok" : "FAILED", LittleFS.usedBytes(), LittleFS.totalBytes());
  Serial.printf("GPS             %lu characters, %d satellites%s\n", gps.charsProcessed(), (int)gps.satellites.value(),
                gps.charsProcessed() < 10 ? ": check GPS TX to GPIO16" : "");
  Serial.printf("slowest step    %lu us of 20000\n", (unsigned long)step_us);
  Serial.printf("missed readings %lu\n", (unsigned long)missed);
  // Feed the estimator an invented 1 m move to the left at 8 m/s over 1.2 s.
  static SwerveEstimator e;
  float found = 0;
  e.reset();
  for (int i = 0; i < 400; i++) {
    const RoadEvent r = e.update(inventedYaw(i * SwerveEstimator::DT - 5), 9.81f, BENCH_SPEED);
    if (r.kind == RoadEvent::SWERVE) found = r.value;
  }
  Serial.printf("estimator       1.00 m move read as %.2f m, %s\n", found, fabsf(found - 1) < 0.15f ? "ok" : "FAILED");
}

void setBench(bool on) {
  bench = on;
  bench_start = millis();
  last_swerve = 0;
  newRide();
  Serial.println(on ? "Bench ride on: 8 m/s along the simulated road. Turn the board left about 8 degrees and back." : "Bench ride off");
}

// ---------- Main ----------

void setup() {
  Serial.begin(115200);
  pinMode(PIN_LED, OUTPUT);
  pinMode(PIN_BUZZER, OUTPUT);
  pinMode(PIN_BUTTON, INPUT_PULLUP);
  Wire.begin(PIN_SDA, PIN_SCL, 400000);
  Serial1.begin(9600, SERIAL_8N1, PIN_GPS_IN, PIN_GPS_OUT);
  LittleFS.begin(true);
  imuBegin();
  loadCautions();
  samples = xQueueCreate(600, sizeof(Sample)); // 12 s, longer than a slow upload
  xTaskCreatePinnedToCore(motionTask, "motion", 4096, nullptr, 3, nullptr, 1);

  WiFi.mode(WIFI_AP_STA);
  WiFi.softAP("PathChinh-" NODE_NAME, HOTSPOT_PASSWORD);
  if (strlen(WIFI_SSID)) WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  web.on("/", [] { web.send_P(200, "text/html", PAGE); });
  web.on("/status", statusJson);
  web.on("/ride.csv", [] {
    File f = LittleFS.open(RIDE, "r");
    if (f) web.streamFile(f, "text/csv");
    else web.send(404, "text/plain", "No ride stored yet");
    f.close();
  });
  web.begin();
  Serial.printf("\nPathChinh node %s, firmware %s\nHotspot PathChinh-%s, page http://%s\n", NODE_NAME, FIRMWARE, NODE_NAME,
                WiFi.softAPIP().toString().c_str());
  delay(200);
  selfTest();
}

void handleButton() {
  static uint32_t down = 0;
  static bool used = false;
  if (digitalRead(PIN_BUTTON) == LOW) {
    if (!down) down = millis(), used = false;
    if (!used && millis() - down > 2000) {
      used = true;
      Serial.printf("Upload: %s\n", upload());
    }
  } else if (down) {
    if (!used && millis() - down > 40) setBench(!bench);
    down = 0;
  }
}

void loop() {
  while (Serial1.available()) gps.encode(Serial1.read());
  web.handleClient();
  handleButton();

  switch (Serial.available() ? Serial.read() : 0) {
    case 't': selfTest(); break;
    case 'b': setBench(!bench); break;
    case 'd':
      if (bench) dodge_start = millis();
      Serial.println(bench ? "Invented dodge added" : "Start a bench ride first: b");
      break;
    case 'u': Serial.printf("Upload: %s\n", upload()); break;
    case 'p': {
      File f = LittleFS.open(RIDE, "r");
      while (f && f.available()) Serial.write(f.read());
      f.close();
    }
  }

  const uint32_t now = millis();
  const bool gps_ok = gps.location.isValid() && gps.location.age() < 2000 && gps.speed.isValid();
  const float bench_seconds = (now - bench_start) / 1000.0f - 2.5f; // Still first, to learn the gyro offset
  const bool bench_moving = bench_seconds > 0 && bench_seconds * BENCH_SPEED < BENCH_METRES;
  speed_now = bench ? (bench_moving ? BENCH_SPEED : 0) : gps_ok ? gps.speed.mps() : 0;
  if (now - last_fix >= 1000 && (bench || gps_ok)) {
    last_fix = now;
    double lat = gps.location.lat(), lon = gps.location.lng();
    if (bench) {
      // The simulated road runs east from 0,0, which is open sea.
      lat = 0;
      lon = constrain(bench_seconds * BENCH_SPEED, 0, BENCH_METRES) / 111194.93;
    }
    if (speed_now > 1) {
      addLine("fix,%lu,%.6f,%.6f,%.2f\n", (unsigned long)now, lat, lon, (float)speed_now);
      fixes++;
    }
    checkPlaces(lat, lon);
  }

  Sample x;
  while (xQueueReceive(samples, &x, 0)) judge(x);

  // Send the ride after 30 s parked.
  if (speed_now > 1 || !fixes) parked_since = now;
  if (now - parked_since > 30000) {
    Serial.printf("Upload: %s\n", upload());
    parked_since = now;
  }

  const bool warn = now < warn_until;
  digitalWrite(PIN_BUZZER, warn && now % 500 < 250);
  digitalWrite(PIN_LED, warn || now < lit_until);
  delay(2);
}
