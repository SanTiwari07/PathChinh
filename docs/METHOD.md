# Method

**Demo video:** [watch on Google Drive](https://drive.google.com/file/d/1Q6tqXu3xvljrSMaBh_DOL3H36gjYQQhk/view?usp=sharing), 1 min 55 s.

One question: **do riders who normally hold their line keep moving sideways at this place?**

## 1. Find a sideways move

Two sources give the same kind of answer: did this rider shift by 60 cm or more in this section?

| | Camera tracks | Rider node |
|---|---|---|
| Input | Position of every vehicle over time, from a fixed camera or drone | Turn rate and GPS from a box on the bike |
| Section | A fifth of the camera view | 100 m of road |
| Rule | Median position across the road before and after, in fixed time windows | Heading times speed, added up over a side-step shape |
| Code | [`detect.rs`](../crates/pathchinh-core/src/detect.rs) | [`swerve.h`](../hardware/rider-node/firmware/pathchinh_node/swerve.h), [`ride.rs`](../crates/pathchinh-core/src/ride.rs) |

We do not include the step from video to tracks. Any tracker that writes ID, class, x, y and time will do.

## 2. Compare riders with themselves

Counting swerves only finds busy roads. Some riders also weave all the time. So each rider is their own control.

1. Keep riders seen in at least 3 sections.
2. For each rider, take their share of sections with a shift.
3. For one section, those shares give the exact chance of seeing this many shifts if the place did not matter (Poisson-binomial).
4. Multiply by the number of sections checked, because more checks mean more lucky hits (Bonferroni).

A section is marked **inspect** only if all three hold:

- at least **15** matched riders
- at least **5 more riders per 100** shifted here than the same riders did elsewhere
- chance of a fluke at most **5%** after step 4

Fewer than 15 riders gives **needs more riders**, never "safe".

Other vehicles close by are recorded but never decide the result. They only order the list for review.

## 3. A person decides

PathChinh says "look here". An engineer looks at the clips or visits, and records what they found. Only a confirmed hazard reaches riders. After a repair the count for that section restarts, so new rides show whether it worked.

## What "no signal" means

Not "safe". It means this test did not see riders avoiding a place. If every rider hits the hazard, or the whole road is bad, riders do not stand out from themselves.
