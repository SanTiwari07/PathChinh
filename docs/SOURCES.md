# Sources

**Demo video:** [watch on Google Drive](https://drive.google.com/file/d/1Q6tqXu3xvljrSMaBh_DOL3H36gjYQQhk/view?usp=sharing), 1 min 55 s.

## Road safety figures

| Figure | Source |
|---|---|
| 2024: two-wheeler occupants 46.2% and pedestrians 20.6% of road deaths; ages 18 to 45 were 66.1% | [Event page, IIT Madras CoERS](https://coers.iitm.ac.in/road-safety-hackathon-2027/) |
| Pothole deaths 1,555 (2020), 1,481 (2021), 1,856 (2022), 2,161 (2023), 2,385 (2024); 9,438 in all | Written reply in the Lok Sabha by the road transport minister, as reported by [Outlook India](https://www.outlookindia.com/national/pothole-deaths-in-india-rise-53-in-5-years-9438-killed-between-2020-2024) and [ThePrint](https://theprint.in/india/pothole-deaths-rise-53-in-5-years-up-accounts-for-over-half-of-9400-fatalities/2854367/), February 2026. We read news reports, not the reply itself |
| Black spot: about 500 m with 5 serious or fatal crashes, or 10 deaths, in 3 years | [MoRTH, 2015](https://morth.gov.in/sites/default/files/comprehensive_compendium_circular/604.29-19.10.2015-Road%20Safety%20Engineering%20Measures.pdf). We did not check for later changes |

## Data

Yawar Ali, K. Ramachandra Rao, Ashish Bhaskar and Niladri Chatterjee, *Microscopic Vehicle Trajectories from Heterogeneous and Area-Based Traffic*, CC BY 4.0: [19699810](https://doi.org/10.5281/zenodo.19699810) and [17948345](https://doi.org/10.5281/zenodo.17948345). We chose a road rectangle, normalised positions and calculated shifts.

## Closest earlier work

| Work | What it does | What we do differently |
|---|---|---|
| [Li et al. 2019](https://www.mdpi.com/2220-9964/8/9/412/htm), [Sensors 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7583950) and others | Phones in vehicles feel the bump. Reports from many vehicles are clustered | They need a vehicle to hit the hazard. We use riders who avoided it |
| [IPDS](https://zenodo.org/records/20760578), our earlier project | Finds potholes in video, confirms with a bump sensor | Any cause, not only potholes. No image model |
| [Bicycle patent US 11772730](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11772730) | Estimates one cyclist's behaviour and road quality from motion sensors | We compare many riders, each with themselves |

In a short search on 25 December 2026 we found no published system that finds road hazards by comparing each rider's swerves with that rider's own rate elsewhere. That is not proof that none exists.

## Prices

Listings seen 25 December 2026: ESP32 and NEO-6M at [Robocraze](https://robocraze.com/), MPU6050 at [Probots](https://probots.co.in/mpu6050-6dof-imu-sensor-module-gyroscope-accelerometer-gy521.html).

## Method

Poisson-binomial distribution for riders with different personal rates; Bonferroni correction for several sections. Both are standard.
