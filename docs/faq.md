# <img src="../img/pepatac_logo_black.svg" alt="PEPATAC" class="img-fluid" style="max-height:35px; margin-top:-15px; margin-bottom:-10px"> FAQ

## How does PEPATAC handle technical or biological replicates?

Currently, PEPATAC intentionally does not incorporate replicate information because there is no universally accepted approach to dealing with replicates, which depends on the biology of the particular samples. Instead, we recommend a two-stage approach: First, individually run each replicate through the pipeline, and evaluate each replicate separately to ensure quality-control. Then, either merge scores of replicates at the peak level, or merge raw fastq files for replicates you wish to keep and re-run the pipeline on the merged sample. For an example of this, see [Corces, et al. The chromatin accessibility landscape of primary human cancers. Science. 2018;362, (Supplemental methods under "Constructing a counts matrix and normalization.")](http://science.sciencemag.org/content/362/6413/eaav1898). 

When deciding whether or not to merge technical replicates, you should first follow basic QC procedures you would perform on any sample (see FAQ question below). But in addition, you can use a cross-replicate comparison to make sure the replicates correspond to one another. There are several ways to do this. For example, calculate the ATAC-seq log2(CPM\*) correlation between each replicate.  

\*CPM = counts + (scaled prior count using edgeR) per million mapped reads ([see Corces et al. (2018) Supplemental methods](http://www.sciencemag.org/content/362/6413/eaav1898/suppl/DC1?_ga=2.156350267.1411041936.1548169732-467771734.1542656281))

## How do I know if my samples or replicates are high quality?

- Look over the sample [fragment length distribution](glossary.md#qc-output) plot(s). For a good quality sample you should observe a well-defined peak &lt; 100-bp representing nucleosome-free regions, a second peak around 200-bp representing mono-nucleosomes, then sequentially weaker peaks representing multiple nucleosomes.
- Observe the individual [TSS enrichment](glossary.md#qc-output) scores for each sample, which is a representation of signal to noise. The TSS reference is the [`refgene_anno`](http://refgenie.databio.org/en/latest/available_assets/#refgene_anno) refgenie asset, which is built from the UCSC RefGene tables (e.g. `refGene.txt.gz`). A TSSE score below 6 is a general cutoff for a sample to be "concerning" — this is an empirical threshold tuned against `hg38` data and represents a comfortable starting point. For `mm10` and other assemblies, score magnitudes can shift slightly because chromosome composition and gene density differ; the thresholds are empirical and may vary based on the individual data set, sequencing depth, and tissue. For published reference numbers, see the [ENCODE ATAC-seq data standards](https://www.encodeproject.org/atac-seq/), which give per-assembly TSSE bands.
- Library complexity metrics (for complete explanations, see [terms and definitions from ENCODE](https://www.encodeproject.org/data-standards/terms/)):
    - [Non-redundant fraction (NRF)](glossary.md#qc-output): values &lt; 0.7 are considered concerning; values &gt; 0.9 are ideal
    - [PCR Bottleneck Coefficient 1 (PBC1)](glossary.md#qc-output): values &lt; 0.7 are considered concerning; values &gt; 0.9 are ideal
    - [PCR Bottleneck Coefficient 2 (PBC2)](glossary.md#qc-output): values &lt; 1.0 represent severe bottlenecking; values &gt; 3.0 are acceptable

## What if I need to restart a run?

If a run failed or timed out, use `looper rerun`:

```console
looper rerun --looper-config /path_to_your/.looper_config.yaml
```

Looper submits the samples that have a failed or waiting status again. Under `looper rerun`, PEPATAC's pipeline interface adds `--resume` to the pipeline command. With `--resume`, the pipeline manager (pypiper) clears the locks that the failed run left on intermediate files, reuses the results that are already finished, and continues from where it stopped. You do not need to edit the pipeline interface. This needs a looper version that sets the `looper.rerun` template variable. With an older looper, add the flag yourself: `looper rerun --command-extra=--resume`.

To submit samples whatever their status, pass `--ignore-flags` to `looper run`. Further reading: [Sample Flags](https://looper.databio.org/en/latest/faq/#why-isnt-a-sample-being-processed-by-a-pipeline-not-submitting-flag-found-_statusflag). The pipeline then finds the results of the earlier run and stops with a message that asks you to choose. Add your choice with `--command-extra`: `--resume` to continue and keep the finished results, or `--force` to start over and overwrite them. For example:

```console
looper run --looper-config /path_to_your/.looper_config.yaml --ignore-flags --command-extra=--force
```

Further reading: [Pypiper CLI: built in arguments](https://pypiper.databio.org/en/latest/cli/)


