// Makes sample ride files with the firmware's own estimator on simulated bike motion.
// g++ -std=c++17 -O2 -D_USE_MATH_DEFINES -o make_rides make_rides.cpp && ./make_rides FOLDER
//
// 24 invented riders on an invented 800 m road at 0,0 (open sea). A hazard at 440 m makes about 45% of
// them dodge by a metre. Each rider also dodges about once elsewhere, for no shared reason.
#include "motion.h"
#include <cstdio>
#include <string>

int main(int argc, char **argv) {
  if (argc != 2) return puts("Usage: make_rides FOLDER"), 1;
  int hit = 0, dodged = 0;
  for (int node = 1; node <= 24; node++) {
    std::mt19937 rng(7000 + node);
    std::uniform_real_distribution<double> uniform(0, 1);
    std::normal_distribution<double> normal(0, 1);
    Ride r;
    r.speed = 6.5 + 3 * uniform(rng);
    r.seconds = 870 / r.speed;
    const bool dodge = uniform(rng) < 0.45;
    const double hazard = 440 / r.speed;
    if (dodge) r.moves.push_back({hazard - 1.4, 1.2, 0.8, uniform(rng) < 0.8 ? 1.0 : -1.0});
    const double other = uniform(rng) * 800;
    if (fabs(other - 440) > 60) r.moves.push_back({other / r.speed, 1.3, 1.0, uniform(rng) < 0.5 ? 0.9 : -0.9});
    if (!dodge && uniform(rng) < 0.6) r.jolt_at = hazard, hit++;
    dodged += dodge;

    char name[32], path[512];
    snprintf(name, sizeof name, "sample-%02d", node);
    snprintf(path, sizeof path, "%s/%s.csv", argv[1], name);
    FILE *f = fopen(path, "wb");
    if (!f) return perror(path), 1;
    fprintf(f, "pathchinh-ride,1,%s,%08x,0.1.0,1\n", name, (unsigned)rng());
    SwerveEstimator estimator;
    int i = 0;
    for (const Reading &x : simulate(r, 8000 + node)) {
      const long ms = lround((x.t + 2) * 1000);
      if (x.t >= 0 && i++ % 50 == 0) {
        const double east = x.distance + 2.5 * normal(rng), north = 2.5 * normal(rng); // GPS error
        fprintf(f, "fix,%ld,%.6f,%.6f,%.2f\n", ms, north / 111194.93, east / 111194.93, x.speed);
      }
      const RoadEvent e = estimator.update(x.gyro_z, x.accel_z, x.speed);
      if (e.kind != RoadEvent::NONE)
        fprintf(f, "%s,%ld,%.2f\n", e.kind == RoadEvent::SWERVE ? "swerve" : "jolt", lround(ms - e.seconds_ago * 1000), e.value);
    }
    fclose(f);
  }
  printf("24 rides. %d dodge the hazard, %d hit it.\n", dodged, hit);
}
