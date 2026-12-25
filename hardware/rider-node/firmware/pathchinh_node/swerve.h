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
#pragma once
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
