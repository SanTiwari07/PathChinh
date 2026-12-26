# Pilot, cost and scale

**Demo video:** [watch on Google Drive](https://drive.google.com/file/d/1Q6tqXu3xvljrSMaBh_DOL3H36gjYQQhk/view?usp=sharing), 1 min 55 s.

## Pilot: 8 weeks, one road, 30 riders

Before it, in January 2027: make the first boards and test them on the bench. The pilot is planned for February to April.

| Weeks | Work | Go on only if |
|---|---|---|
| 1–2 | One bike on closed ground, with a chalk mark to steer around | At least 8 of 10 marked dodges found, position within 15 m |
| 3 | An engineer surveys a 2 km road and keeps the list sealed | Survey done before any ride data is seen |
| 4–6 | 30 volunteers ride as normal with a node | At least 15 riders in most sections |
| 7 | Open the sealed list and compare | At least half of flagged sections have a real hazard |
| 8 | Repair, then measure the same section again | Share of riders who shift goes down |

Partners we would need: a road authority such as the city's road department, and one group that rides the same roads daily, such as delivery riders. **We have not approached anyone yet.**

## Cost

| Item | Cost |
|---|---:|
| Parts for one node | ₹1,035 ([list](../hardware/rider-node/parts.csv)) |
| 30 nodes | ₹31,050 |
| Hub | Any laptop. One small program, no cloud bill |
| Camera route | No new hardware if a camera or drone already covers the road |

Not included: the circuit board and its small parts, delivery, labour, spare units, insurance, engineer time.

## Scale

- **Few devices per road.** A section needs 15 riders, not every rider. One delivery rider covers many roads.
- **Little data.** A 10-minute ride is about 20 KB.
- **Little computing.** A 67-minute recording with 1,184 motorcycles is analysed in under a second on a laptop.
- **No training data.** Nothing has to be labelled or retrained for a new city. A new road needs only a line of GPS points.

What gets in the way: riders remembering to charge and carry the box, GPS under flyovers, and road teams with time to visit. A phone app could later replace the box; swinging phones in pockets make that harder.

## Safety and consent

- Riders ride as they normally would. Nobody is asked to dodge anything.
- The box has no screen. The only sound is a short beep before a confirmed place.
- Riders agree in writing, can stop at any time, and can have their node's data deleted.
- Riders are never scored, and no result names one.
