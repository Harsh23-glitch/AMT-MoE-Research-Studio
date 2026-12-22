# Data inventory

The five gzip files contain 45,215 fictional examples. Each decompresses to the publisher's original JSONL bytes. Verify with `sha256sum -c SHA256SUMS` from this directory. Treat each release and split separately.

| Folder | Publisher and source | Scope |
|---|---|---|
| CHI-TUM/MentalKG | [Chair of Health Informatics, Technical University of Munich](https://huggingface.co/datasets/CHI-TUM/mentalkg) | 41,315 synthetic English/German node prediction entries, original train/dev/test partitions. Concept extraction only. Excludes clinical decisions and real-user modeling. |
| CobuildX-AI/IndicEmotionDetX | [Sudalai Rajkumar and Sairaam Varadarajan, CobuildX AI, v0.1](https://doi.org/10.57967/hf/12476) | 3,900 synthetic emotion examples including 300 Hindi examples. Keep dev and test for evaluation only. Never use in training. |

Both datasets are provided under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit the original authors, retain license links and identify modifications. Only packaging and folder paths changed. Source cards accompany the files and describe the full upstream releases. No endorsement implied. No human clinical labels or healthy controls are supplied.

Reddit, YouTube and Twitter-X folders contain provenance notes only. Keep all future clinical records and identifying information outside this public repository.
