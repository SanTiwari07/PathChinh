# Choices fixed before running the full datasets

Written 25 December 2026, before any full-length result was computed. Git history shows the order.

| Site | Recording | Rectangle (entry X, exit X, low Y, high Y), m | Why |
|---|---|---|---|
| NDA_1 | 41 min, Noida | -20, 120, 44, 58 | Same rectangle as the earlier 120 s excerpt |
| NDA_2 | 41 min, Noida | 120, -20, 23, 35 | Main carriageway, travel towards -X |
| DEL_4 | 67 min, Delhi | 0, 200, 0, 10.5 | Full site as described in the dataset paper |

- Primary threshold: 60 cm. 45 cm and 75 cm are sensitivity checks only.
- Screen: five zones, at least 15 matched riders, at least 5 points excess, adjusted p at most 0.05.
- Rectangles were drawn from plots of vehicle paths, not from surveyed road edges.

## Predictions

1. **NDA_1:** a side road joins the carriageway at X of about 100 to 115 m. If the screen works, zone 5
   (X 92 to 120) should stand out, or zone 4 beside it.
2. **NDA_2:** traffic crosses near X of about 100 to 115 m, which is zone 1 (X 92 to 120, the entry). Zone 1 loses
   coverage at the edge of the view, so it may be hard to judge.
3. **DEL_4:** a straight midblock section with no known feature. No prediction.

A flag would show that the screen finds places where road layout moves riders sideways. It would
**not** show that a place is dangerous. None of these recordings has hazard labels.
