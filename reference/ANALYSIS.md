# PathChinh analysis | Theme 02 | 24 December 2026

**Which stretch deserves a closer look when riders repeatedly move sideways, even on an empty road?** This project locates unusual concentrations of observed motorcycle movements for human review. It does not determine the cause, crash risk or hazard severity.

## Open first

Extract the ZIP. Open baseline.html in a browser. No server is needed. Compare the two synthetic cases and the real Noida excerpt. The unlabelled Noida report is a pipeline demonstration. It is not the Delhi DEL_4 result. See the PDF for figures, caveats and a demo sequence.

## Reproduce on Windows

Use Python 3.11 or 3.12 in the extracted folder. The first two runs use only the standard library. Outputs must be new directories. A Mac or Linux installation can substitute python3 for py.

    py noida.py --out my_noida
    py benchmark.py my_trials
    py -m pip install numpy
    py -m unittest -v

Open my_noida/report.html. Check input_audit.json, observations.csv, excluded.csv and zones.csv. To reproduce the sensitivity check, run noida.py again with --threshold 0.45 or --threshold 0.75 and a different --out. The committed sensitivity folder contains all three summary tables. The 0.60 m choice preceded the sensitivity check. Do not select the most favourable result afterwards.

## Requested Delhi input

    py del4.py --out delhi_run

Or place the authorised file on disk and run

    py del4.py --file "D:\Traffic\DEL_4.csv" --out delhi_run

The first command downloads the public dataset from https://zenodo.org/records/17948345 if data/DEL_4.csv is absent. This host returned HTTP 403 during preparation. No DEL_4 file or result is bundled. The loader was checked on a constructed DEL-style comma-separated fixture and real semicolon-separated NDA data, not the original Delhi file. Confirm authors, licence and version on the record before reuse. Record URL, size, sample interval, header and processing choices. Never rename a different site as DEL_4.

Input columns expected are Track ID, Type, x [m], y [m], Time [s]. Time must be in seconds. The importer measures median within-track interval, rejects invalid sampling and uses a common time grid for proximity. Rounding can move a timestamp by up to half a step. The 30 fps in the paper is not assumed to be the sampling rate of an exported CSV. Unknown classes are enumerated in input_audit.json. Examine them before use. The automatic DEL_4 rectangle estimates the dominant X direction and centre, using a provisional 200 × 10.5 m footprint from the paper. Verify the geometry and signs visually. Re-run with --bounds ENTRY_X EXIT_X MIN_Y MAX_Y using confirmed metre coordinates. Rotate non-axis-aligned data into road coordinates first. For multiple directions use independent views.

## How to interpret the screen

1. Split a straight road rectangle into five equal longitudinal zones. Require a stable motorcycle class, forward travel, temporal coverage and a usable local history. Tracks can be excluded for gaps, insufficient history or travel, suspected ID switches and poor coverage. Zone 1 may have less history. A blank rate means no eligible denominator.
2. Compare median lateral positions over short windows around a potential event. Under calibrated inputs the default requires a shift of at least 0.60 m, prior drift no more than 0.28 m and at least 1 m forward movement. This favours abrupt movement and can miss slower changes. Nearby means another tracked centre within 4 m longitudinally and 1.6 m laterally over two or more samples. Those values are working assumptions, not engineering standards.
3. Merge consecutive movement windows within 0.4 s. Keep the strongest absolute displacement independently of nearby vehicles. Count at most one positive per rider per zone. Both review (nearby) and shift_only (no peer) count. Movement near a zone boundary can be localised to a neighbouring zone. No lane-change intent or near miss is inferred.
4. Include riders with three or more eligible zones in the location comparison. For each zone, average those riders’ binary shift indicators. For the same riders, average each person's fraction of other eligible zones with a shift. This prevents comparing a raw busy-zone count with an unrelated population.
5. For a rider with k positive zones across m eligible zones, the conditional null assigns equal chance k/m to each eligible location. Compute the upper tail of the resulting Poisson-binomial distribution by convolution across riders. Multiply by five, capped at one, for the five zones. Require 15 matched riders, at least 5 percentage points excess and adjusted p no greater than .05. These are exploratory settings. The calculation assumes independent riders and comparable opportunities across zones. Groups, traffic waves, differing dwell times, turning lanes and road geometry can violate these assumptions. No adjustment is made across sites, thresholds or repeated video windows. Validate any lead on separate data.
6. Prioritise passing locations by nearby-shift rate, then excess. Check footage and competing explanations before requesting an engineering inspection. The absence of a signal does not certify safety.

## Video path and human validation

    py -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe run.py --video "D:\Traffic\road.mp4" --limit 900 --overlay --out pilot

Choose a fixed, authorised, de-identified constant-frame-rate recording. Click entry left, entry right, exit right, exit left around a rectangular ground area. Press Enter to accept or R to reset. The bottom midpoint of the detected vehicle is projected into road coordinates. Use --roi pilot/roi.json only with an identical camera view. Add --width 7 --length 60 only if these are actual measured metres. Without dimensions the video path uses earlier fractional thresholds and must be kept separate from metre-based results. The default pretrained YOLOv8n vehicle weights may download on first use. Use --weights with trusted local weights for offline use. The detector must include motorcycle. The private overlay is unredacted. The CPU path is default. For a configured CUDA environment try --device 0.

Verify IDs through occlusion on the overlay, count missed riders independently and review matched positives and negatives without looking at predictions. First mark all passes independently in continuous windows, then align them to blind_labels.csv. Record yes for a qualifying shift whether or not a peer is present, no for a normal pass, uncertain for ambiguous observations. Keep the original row keys. Run py run.py --validate pilot/blind_labels.csv. This tests only tracked rows, so also report completely missed IDs, duplicates, exclusions and reviewer disagreement. The old dropdown worksheet used a different definition and cannot serve directly as these labels. No actual camera footage, model runtime, GPU, accuracy or field safety effect has been verified.

## Reproducibility and origin

The source sample, derivatives and links are documented in SOURCES.md. This is an AI-assisted research package. Review the rules and credit all assistance and inputs. Preserve the original team's IPDS and signal-analysis contributions as prior work. No outside repository code is bundled. For a submission include your own verified changes, roles, authorised sample, results, pilot costs, two-minute demo and pitch links. The event material lists a 26 December submission deadline. Confirm the current Unstop stage and declarations before uploading.
