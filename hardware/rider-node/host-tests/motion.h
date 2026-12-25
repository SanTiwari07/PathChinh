// Invented bike motion turned into what an MPU6050 would read. For testing only.
#pragma once
#include "../firmware/pathchinh_node/swerve.h"
#include <random>
#include <vector>

struct Move {
  double start, out, hold, metres; // Go across in `out` s, stay `hold` s, then come back.
  double skew = 0;                 // 0 is even. 0.4 reaches the sideways peak early and eases off late.

};

struct Ride {
  double speed = 9;               // m/s
  double seconds = 20;
  std::vector<Move> moves;
  double curve_radius = 0;        // Road curve, metres. 0 is straight.
  double corner_at = -1;          // Start of a 90 degree corner taken over 3 s
  double jolt_at = -1;
  // Imperfections
  double gyro_noise = 0.010;      // rad/s, vibration included
  double gyro_offset = 0.02;      // rad/s, learned while parked
  double weave = 0.06;            // m, slow natural wander
  double speed_error = 0.4;       // m/s, 1 Hz GPS speed
};

struct Reading {
  float gyro_z, accel_z, speed;
  double t, distance;
};

// Minimum-jerk path. Deliberately not the shape the estimator fits.
inline double smooth(double t) {
  t = t < 0 ? 0 : t > 1 ? 1 : t;
  return t * t * t * (10 - 15 * t + 6 * t * t);
}

inline double bend(double t, double skew) { return t <= 0 || t >= 1 ? t : t + skew * t * (1 - t); }

// Two seconds parked, then the ride.
inline std::vector<Reading> simulate(const Ride &r, unsigned seed) {
  std::mt19937 rng(seed);
  std::normal_distribution<double> normal(0, 1);
  std::uniform_real_distribution<double> uniform(0, 1);
  const double dt = SwerveEstimator::DT, g = 9.80665, phase = uniform(rng) * 6.28;
  auto lateral = [&](double t) {
    double y = r.weave * sin(2 * M_PI * 0.22 * t + phase) + 0.4 * r.weave * sin(2 * M_PI * 0.5 * t + 2 * phase);
    for (const Move &m : r.moves)
      y += m.metres * (smooth(bend((t - m.start) / m.out, m.skew)) - smooth((t - m.start - m.out - m.hold) / m.out));
    return y;
  };
  std::vector<Reading> out;
  double gps_speed = 0, distance = 0;
  for (int i = -(int)(2 / dt); i < r.seconds / dt; i++) {
    const double t = i * dt;
    if (i < 0) {
      out.push_back({(float)(r.gyro_offset + 0.1 * r.gyro_noise * normal(rng)), (float)g, 0, t, 0});
      continue;
    }
    if (i % 50 == 0) gps_speed = r.speed + r.speed_error * normal(rng);
    const double h = 0.01;
    const double vy = (lateral(t + h) - lateral(t - h)) / (2 * h);
    const double ay = (lateral(t + h) - 2 * lateral(t) + lateral(t - h)) / (h * h);
    double yaw = ay / r.speed / (1 + pow(vy / r.speed, 2));
    if (r.curve_radius) yaw += r.speed / r.curve_radius;
    if (r.corner_at >= 0) {
      const double q = (t - r.corner_at) / 3;
      if (q > 0 && q < 1) yaw += (M_PI / 2) / 3 * (1 - cos(2 * M_PI * q));
    }
    const double lean = atan(r.speed * yaw / g);
    double az = g / cos(lean) + 1.2 * normal(rng);
    if (r.jolt_at >= 0 && t >= r.jolt_at && t < r.jolt_at + 0.04) az += 18;
    distance += r.speed * dt;
    out.push_back({(float)(yaw * cos(lean) + r.gyro_offset + r.gyro_noise * normal(rng)), (float)az, (float)gps_speed, t, distance});
  }
  return out;
}

struct Seen {
  RoadEvent event;
  double t; // Centre of the event
};

inline std::vector<Seen> detect(const std::vector<Reading> &readings) {
  SwerveEstimator estimator;
  std::vector<Seen> seen;
  for (const Reading &r : readings) {
    const RoadEvent e = estimator.update(r.gyro_z, r.accel_z, r.speed);
    if (e.kind != RoadEvent::NONE) seen.push_back({e, r.t - e.seconds_ago});
  }
  return seen;
}
