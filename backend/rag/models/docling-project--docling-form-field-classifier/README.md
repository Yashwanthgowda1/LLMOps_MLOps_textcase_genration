---
library_name: docling
tags:
  - document-understanding
  - forms
  - key-value
license: apache-2.0
---

# Docling form field classifier

A small gradient-boosted tree model that chooses the key (the printed label)
of each form field in a PDF. Docling uses it in the `form_field` stage with
`form_field_keying="classifier"`. It runs on the CPU with numpy, in tens of
milliseconds per page.

## How it works

For each form field (an AcroForm widget) outside detected tables, Docling
proposes candidate keys: the candidates of the geometric keying, and text
candidates from the page's words (a part of a text line, up to three stacked
lines, a caption along the field's row, a header above it in its column). The
model gives each candidate a probability from 97 features (geometry, text,
and how the candidate compares with the other candidates of the field). Each
field takes its most probable candidate.

The model does not read the AcroForm field names or tooltips (`/T`, `/TU`).

## File

`model.npz`: 400 trees (up to 63 leaves each) stored as numeric arrays and a
JSON list of feature names. Docling reads it with `numpy.load(...,
allow_pickle=False)`, so the file cannot run code, and it checks the arrays
and feature names when the pipeline starts.

## Training data

11,984 AcroForm pages from the training split of CommonForms, converted with
Docling. The training key of a field is the key that at least two of three
sources agree on (Docling's geometric keying, the AcroForm tooltip, and a
vision-language model), or the vision-language model's key when they do not
agree. The evaluation forms are not in the training data.

## Evaluation

Key accuracy with the AcroForm widget boxes as fields. A key is correct when
the intersection with the reference key box is at least 50% of the reference
box and at least 40% of the predicted box.

| Evaluation set | Geometric keying | This model |
|---|---|---|
| 100 validation pages, independent annotation, fields outside tables (1,912) | 58.8% | 85.7% |
| Same pages, all fields (2,417) | 54.0% | 75.2% |
| 14 hand-labelled pages, fields outside tables (534) | 75.8% | 85.8% |

The 100 validation pages are CommonForms forms that are not in the training
data; their reference keys come from an annotation made without seeing the
output of either system. The candidates were designed while looking at the 14
hand-labelled pages, so that number is a little optimistic.

## Limitations

- Fields in detected tables keep the table keying of the geometric mode.
- A page without a text layer, or above the size limits of the stage, uses
  the geometric keying.
- Trained on AcroForm pages, mostly in English.
