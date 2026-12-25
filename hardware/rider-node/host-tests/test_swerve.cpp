// g++ -std=c++17 -O2 -D_USE_MATH_DEFINES -o test_swerve test_swerve.cpp && ./test_swerve
// Runs the firmware's own estimator on simulated bike motion. No real ride is involved.
#include "motion.h"
#include <cstdio>
#include <cstdlib>

static int swerves(const std::vector<Seen> &seen) {
  int n = 0;
  for (const Seen &s : seen) n += s.event.kind == RoadEvent::SWERVE;
  return n;
}

int main(int argc, char **argv) {
  const int RUNS = 40;
  const unsigned SEED = argc > 1 ? atoi(argv[1]) : 0; // Another number gives fresh random rides
  int failures = 0;
  auto expect = [&](bool ok, const char *what) {
    printf("%s %s\n", ok ? "ok  " : "FAIL", what);
    failures += !ok;
  };

  printf("condition,speed_kmh,detail,runs,detected,mean_abs_error_m\n");
  int fast_hits = 0, fast_runs = 0;
  for (double speed : {5.0, 8.0, 11.0, 15.0}) {
    for (double out : {0.8, 1.2, 1.6, 2.0, 3.0}) {
      int hits = 0;
      double error = 0;
      for (int i = 0; i < RUNS; i++) {
        Ride r;
        r.speed = speed;
        r.moves = {{8 + i * 0.01, out, 1.0, i % 2 ? 1.0 : -1.0}};
        for (const Seen &s : detect(simulate(r, SEED + 100 + i))) {
          const bool right_time = fabs(s.t - r.moves[0].start - out / 2) < 1.0;
          const bool right_side = s.event.value * r.moves[0].metres > 0;
          if (s.event.kind == RoadEvent::SWERVE && right_time && right_side) {
            hits++;
            error += fabs(fabs(s.event.value) - 1.0);
            break;
          }
        }
      }
      printf("one_metre_dodge,%.0f,%.1f s across,%d,%d,%.2f\n", speed * 3.6, out, RUNS, hits, hits ? error / hits : 0);
      if (speed >= 8 && out <= 1.6) fast_hits += hits, fast_runs += RUNS;
    }
  }

  // Less tidy dodges
  int untidy_hits = 0, untidy_runs = 0;
  auto untidy = [&](const char *name, double hold, double skew) {
    int hits = 0;
    double error = 0;
    for (int i = 0; i < RUNS; i++) {
      Ride r;
      r.moves = {{8 + i * 0.01, 1.4, hold, i % 2 ? 1.0 : -1.0, skew}};
      for (const Seen &s : detect(simulate(r, SEED + 1500 + i))) {
        if (s.event.kind != RoadEvent::SWERVE || fabs(s.t - 8.7) > 1.2 || s.event.value * r.moves[0].metres < 0) continue;
        hits++;
        error += fabs(fabs(s.event.value) - 1.0);
        break;
      }
    }
    printf("%s,32,1.4 s across,%d,%d,%.2f\n", name, RUNS, hits, hits ? error / hits : 0);
    untidy_hits += hits, untidy_runs += RUNS;
  };
  untidy("quick_out_slow_settle", 1.0, 0.4);
  untidy("half_second_pause", 0.5, 0);
  untidy("no_pause", 0, 0);

  auto quiet = [&](const char *name, const char *detail, Ride r, int runs) {
    int found = 0;
    for (int i = 0; i < runs; i++) found += swerves(detect(simulate(r, SEED + 500 + i))) > 0;
    printf("%s,%.0f,%s,%d,%d,\n", name, r.speed * 3.6, detail, runs, found);
    return found;
  };
  Ride straight;
  straight.seconds = 60;
  const int false_straight = quiet("straight_minute", "normal wander", straight, 60);
  Ride curve = straight;
  curve.curve_radius = 150;
  const int false_curve = quiet("curve_minute", "150 m radius", curve, 60);
  Ride corner;
  corner.speed = 5;
  corner.corner_at = 8;
  const int false_corner = quiet("street_corner", "90 degrees in 3 s", corner, RUNS);
  Ride small;
  small.moves = {{8, 1.2, 1.0, 0.3}};
  const int false_small = quiet("small_dodge", "0.3 m", small, RUNS);
  Ride rough = straight;
  rough.gyro_noise = 0.04;
  const int false_rough = quiet("rough_minute", "four times the gyro noise", rough, 60);

  Ride bump;
  bump.jolt_at = 9;
  int jolts = 0;
  for (int i = 0; i < RUNS; i++) {
    const auto seen = detect(simulate(bump, SEED + 900 + i));
    jolts += seen.size() == 1 && seen[0].event.kind == RoadEvent::JOLT;
  }
  printf("hit_not_dodged,%.0f,0.04 s jolt,%d,%d,\n", bump.speed * 3.6, RUNS, jolts);

  printf("\n");
  expect(fast_hits >= 0.95 * fast_runs, "finds at least 95% of one-metre dodges at 29 km/h or faster within 1.6 s");
  expect(untidy_hits >= 0.80 * untidy_runs, "finds at least 80% of less tidy dodges");
  expect(false_straight <= 1, "at most 1 false swerve in 60 straight minutes");
  expect(false_curve <= 1, "at most 1 false swerve in 60 minutes of steady curve");
  expect(false_corner <= 2, "street corners are not swerves");
  expect(false_small <= 2, "a 0.3 m dodge stays below the threshold");
  expect(false_rough <= 6, "at most 6 false swerves in 60 minutes of heavy vibration");
  expect(jolts == RUNS, "a pothole hit is a jolt, not a swerve");
  return failures != 0;
}
