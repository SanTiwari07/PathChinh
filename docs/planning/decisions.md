# Decisions

| Decision | Why |
|---|---|
| Theme 02 | The method is about riders. It fits this theme directly |
| Read avoidance, not bumps | Bump detectors need someone to hit the hazard first |
| Compare riders with themselves | Plain counting flagged 60 of 60 simulated roads that had nothing wrong |
| Rust for all analysis and the server | Requested, and one small program with no setup. Python stays only as the answer key |
| No machine learning | Nothing to label, and every flag can be explained with three numbers |
| Keep the slow-shift detector out | It flagged places on real tracks that we cannot confirm |
| Publish the failed prediction for NDA_1 | It is the result |
| Draw a new PCB, but do not claim it works | The earlier rig had a clock we do not need and no buzzer, light or button. It cannot be made and tested before the deadline, so every page says so |
| Warn riders only after a person confirms | A false beep teaches riders to ignore it |
| Keep simulated and real rides apart in the server | So a demo can never look like field evidence |
