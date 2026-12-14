# Reconstructing a two-line vocal passage

The original experiment compared 18 ways to reconstruct the same 7.42 seconds of singing. The goal was to test which features of the performance could be kept when replacing a line. The [measurements for all takes](results.csv) contain method names and aggregate scores. Recordings, lyrics, model weights and individual voice references are excluded.

## Controls

- The target lines were held out of the pool of voice references. Other passages supplied the voice examples. Depending on the run, numeric word landmarks, pitch contours, a synthesized hum or another generated performance guided the model.
- The same backing track played under every reconstruction. Each replacement was matched to the reference phrase's integrated loudness. Vocal-only and in-context excerpts used the same time position.
- A browser player shuffled the methods and hid their names. A listener could compare adjacent takes with the original and keep a preferred version.

## Two paired comparisons

| AuK performance | Timing MAE | Median pitch error | Voiced coverage |
| --- | ---: | ---: | ---: |
| Continuous, take 10 | 163.96 ms | 114.92 cents | 77.34% |
| Continuous corrected, take 03 | 10.09 ms | 18.54 cents | 92.64% |
| Separate lines, take 16 | 64.69 ms | 92.30 cents | 79.13% |
| Separate lines corrected, take 07 | 7.52 ms | 18.05 cents | 90.06% |

The aligner estimated the centers of 23 words from Wav2Vec2 letter emissions. Timing error averages the absolute differences between corresponding centers. The reference supplied both timing and pitch targets for the corrected takes. These are fitting results from one passage. They cannot establish performance on new songs.

Pitch error uses frames voiced in both signals. For example, take 08 scored 8.29 cents with 78.93% coverage, while take 06 scored 8.67 cents with 91.05% coverage. Looking at pitch error alone would hide that difference. None of these measures directly scores intelligibility or vocal identity.

The CSV records the earlier experimental pipeline. Its pitch analysis used a 10 ms step, with duration matching and fades at the joins. The packaged tool uses a 5 ms pitch analysis grid sampled every 10 ms for reporting, fades inside the edit, and reports projected timing unless you independently re-align. The separate synthetic demo exercises the code without redistributing the inputs.

## External model projects

The original runs used [AuK](https://github.com/Tencent-Hunyuan/AuK), [SoulX-Singer](https://github.com/Soul-AILab/SoulX-Singer), [Seed-VC](https://github.com/Plachtaa/seed-vc), [kNN-SVC](https://github.com/SmoothKen/knn-svc), [YingMusic-Singer-Plus](https://github.com/ASLP-lab/YingMusic-Singer-Plus) and [Amphion Vevo2](https://github.com/open-mmlab/Amphion/tree/main/models/svc/vevo2). The repository contains the editing and evaluation tools. Each upstream project distributes its own models and code.
