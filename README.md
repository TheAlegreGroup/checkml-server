---
title: CheckML
emoji: 🩺
colorFrom: red
colorTo: indigo
sdk: gradio
sdk_version: 6.14.0
python_version: 3.12.12
app_file: app.py
suggested_hardware: cpu-basic
pinned: false
license: mit
short_description: Check the reliability and weaknesses of chemical ML models
---

![CheckML — Model Reliability Assessment](Logo_init.png)

[![GitHub Actions](https://img.shields.io/github/actions/workflow/status/TheAlegreGroup/checkml-server/deploy-huggingface.yml?branch=main&label=GitHub%20Actions&logo=githubactions)](https://github.com/TheAlegreGroup/checkml-server/actions/workflows/deploy-huggingface.yml)
[![Codecov](https://img.shields.io/codecov/c/github/TheAlegreGroup/checkml-server/main?label=Codecov&logo=codecov)](https://codecov.io/gh/TheAlegreGroup/checkml-server)
[![Read the Docs](https://img.shields.io/readthedocs/checkml?label=Read%20the%20Docs&logo=readthedocs)](https://checkml.readthedocs.io/en/latest/CheckML/score.html)
[![CheckML version](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2FTheAlegreGroup%2Fcheckml-server%2Fmain%2Fcheckml_versions.json&query=%24.versions%5B-1%3A%5D.id&label=CheckML&prefix=v&color=blue)](checkml_versions.json)

This repository contains the interface for the
[CheckML web server](https://www.checkml.org).

CheckML is an independent [Python package](https://github.com/TheAlegreGroup/checkml), using ROBERT as its numerical backend.
Please submit changes to CheckML's core code, evaluation methods, and protocols
to the CheckML package repository; shared numerical changes belong in ROBERT.

## Terminal and Python use

Install `checkml` for evaluation and `robert[full]` for model training.
Activate the corresponding environment, then run:

```shell
robert --help
checkml --help
robert --csv_name "training.csv" --names "Name" --y "Target_values"
checkml --csv_name "final_descriptors.csv" --names "Name" --y "Target_values"
```

ROBERT trains/selects models; CheckML evaluates a supplied model using its final
descriptors. CheckML defaults to MVL; add `--model_params "model_params.csv"` for
another estimator. Running `checkml` without options opens the desktop interface.
For source installations, run `python -m pip install -e .` in the ROBERT checkout
to regenerate its commands.

In scripts or Jupyter, use `from robert import RobertModel` to train/predict, or
`from checkml import checkml` and call
`checkml(csv_name="final_descriptors.csv", names="Name", y="Target_values")`.
See the [CLI guide](https://robert.readthedocs.io/en/latest/Install/command_line.html),
[ROBERT API](https://robert.readthedocs.io/en/latest/API/robert.api.html) and
[CheckML Python guide](https://checkml.readthedocs.io/en/latest/CheckML/checkml_python.html).

## Evaluation reports

After evaluation, **Results → Downloads** provides the PDF, an editable Word
methods report (`*_methods.docx`) and the results ZIP. The Word file is also
stored beside its PDF inside the ZIP. It contains recorded evaluation settings,
protocols, scores, subscores and warnings, with highlighted fields for authors
to complete the feature-generation, selection/tuning and dataset/report
availability disclosures. Whenever possible, submit the evaluated CSV and PDF
with the ESI through the journal's submission portal.

CheckML cannot detect earlier feature-selection or tuning leakage from a final
descriptor CSV. The third Dataset checks confirmation asks authors to download
and complete the Word methods report.
It links to the feature-selection leakage guidance and asks authors to include
the completed report sections in any resulting publication's Supporting Information.
