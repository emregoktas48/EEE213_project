---
title: Presentation
---

# Presentation

[← Home](index.md)

## Final presentation (Week 15)

The final presentation is a five-minute walkthrough of the [home page](index.md), one screen at a time:

| Time | Content |
|---|---|
| 0:00–0:30 | Introduction and both abstracts |
| 0:30–2:30 | Numerical problem: circuit, methods, order check, result, limitation (details: [numerical page](numerical.md)) |
| 2:30–4:30 | Data and model: dataset, five models, test results, limitation (details: [model page](model.md)) |
| 4:30–5:00 | Closing |

**Video recording:** [EEE213 Term Project (YouTube, 4:35)](https://youtu.be/StXdBjnYdfI)

**Note (24 December 2026).** The video was recorded before the model was retrained on real power. It gives the model results in dB (for example, a test MAE of 0.645 dB). The current results, in nanowatts, are on the [model page](model.md). The numerical part is unchanged.

## Week 10 — Method presentation: random forest (method #8)

How a random forest works, and one example. The same method is one of the five models of the term project.

- Slides (PDF): [Random forest — EEE213 method presentation](slides/rf_method_presentation.pdf)
- The results in these slides are printed by `python code/rf.py` (console log: [code/rf_output.txt](code/rf_output.txt)).

## Week 10 — Generalisation, validation and evaluation

How to tell whether a model will also work on new data: training, validation and test sets, cross-validation and learning curves.

- Slides: [PDF](slides/w10_generalisation_validation.pdf) · [PowerPoint](slides/w10_generalisation_validation.pptx)
- Every number in the slides is printed by `python code/w10_eval.py` (console log: [code/w10_output.txt](code/w10_output.txt)).
- Both Week 10 decks use the Week 9 power-plant data (`code/ccpp.csv`), as the Week 10 task required. The term project itself uses a different dataset (see [the model page](model.md)).
- Split: the course split, with the first 7654 rows for training and the last 1914 rows for testing. All hyperparameters were chosen by 5-fold cross-validation (seed 0) on the training rows, and the test set was used once.

[← Home](index.md)
