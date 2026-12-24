# Run <img src="../img/pepatac_logo_black.svg" alt="PEPATAC" class="img-fluid" style="max-height:35px; margin-top:-15px; margin-bottom:-10px"> in a conda environment.

We also enable setup of the pipeline using `conda`. As with container-based approaches, some native installation is required for complete setup. 

## 1: Clone the `PEPATAC` pipeline

```console
git clone https://github.com/databio/pepatac.git
```

## 2: Install bioinformatic tools

`conda` installs all the required tools for you — you do **not** need to install any of them by hand.

If you have an R library set up outside `conda` (common on clusters with an R module), point `R_LIBS` at the new environment's R library **before** you create it. Creating the environment builds some R data packages, such as `GenomicDistributionsData`, and R installs them into the first library on its path. If that is your existing library, R also loads packages compiled for a different R from it, and the install fails with an error like `unable to load shared object ... stringi.so`. Unsetting `R_LIBS` is not always enough, because `~/.Renviron` or a cluster module can add the library back. The environment will be at `<envs directory>/pepatac`; `conda config --show envs_dirs` lists your envs directories, and the first one is usually where it goes.

From the `pepatac/` repository directory:
```{bash}
unset PYTHONPATH R_LIBS_USER
export R_LIBS="$(conda config --show envs_dirs | awk 'NR==2{print $2}')/pepatac/lib/R/library"
conda env create -f requirements-conda.yml
```
This creates the `pepatac` environment containing the required tools — `bedtools`, `bowtie2`, `samtools`, `preseq`, `samblaster`, `skewer`, `macs3`, `gtars`, `pigz`, and the UCSC utilities — alongside `FastQC` (fastq QC) and `picard` (deduplication). It also installs R with most of the R packages `PEPATAC` needs, and the Python packages from `requirements.txt`.

To use `picard` for deduplication (`--deduplicator picard`), point `PICARD` at its jar file after you activate the environment: `export PICARD=$(ls $CONDA_PREFIX/share/picard-*/picard.jar)`.

`PEPATAC` also supports swappable alternatives that are *not* in the default environment: aligner `bwa`, trimmer `trimmomatic`, and peak callers `fseq`/`genrich`/`hmmratac`/`homer`, plus `seqOutBias` for signal tracks. Install any you need with `conda install -c bioconda <tool>`.

Be prepared for this initial installation to take a while to complete.

Note: the subsequent steps all assume you installed with `conda`. To install each program natively instead, [follow the detailed native-install instructions](detailed-install.md).

## 3. Install python packages

`PEPATAC` uses several Python packages under the hood. Not all of these are available through `conda`, so we'll ensure they are installed ourselves to the `pepatac` `conda` environment. From the `pepatac/` directory:

```{bash}
conda activate pepatac
unset PYTHONPATH
python -m pip install --ignore-installed --upgrade -r requirements.txt
```

## 4. Install R packages

`PEPATAC` uses `R` to generate quality control and read/peak annotation plots. We have packaged the `pepatac` specific `R` code into a supporting package called [PEPATACr](https://github.com/databio/pepatac/tree/master/PEPATACr). The `conda` environment already has R and most of the packages `PEPATACr` needs, including `GenomicDistributions` and `GenomicDistributionsData`. Three packages are not on `conda`: `optigrab`, `pepr`, and `PEPATACr` itself.

To ensure these packages are installed to the `pepatac` `conda` environment, make sure to point your `R_LIBS` environment variable to the `conda` environment `R` library. For example:
```{bash}
conda activate pepatac
unset R_LIBS
export R_LIBS="$CONDA_PREFIX/lib/R/library"
export R_LIBS_USER="$CONDA_PREFIX/lib/R/library"
```

To keep this setting each time you activate the environment, including when `looper` activates it to run the pipeline, save it in the environment:
```{bash}
conda env config vars set R_LIBS="$CONDA_PREFIX/lib/R/library" R_LIBS_USER="$CONDA_PREFIX/lib/R/library"
conda deactivate && conda activate pepatac
```
Without it, an R library set up outside `conda` (for example in `~/.Renviron` or by a cluster R module) can come first on R's library path, and the pipeline's R steps fail with an error like `unable to load shared object ... stringi.so`. Check with `Rscript -e '.libPaths()'`: the environment's library should be listed first.

From the `pepatac/` directory, open `R` and install them.
`optigrab` was removed from CRAN in December 2025, so install its last release from the CRAN archive:
```{R}
options(repos = c(CRAN = "https://cloud.r-project.org"))
install.packages("https://cran.r-project.org/src/contrib/Archive/optigrab/optigrab_0.9.2.1.tar.gz", repos = NULL, type = "source")
install.packages("pepr")
install.packages("PEPATACr", repos = NULL, type = "source")
```

## 5: Get genome assets

### 5a: Initialize `refgenie` and download assets

`PEPATAC` needs [`refgenie`](https://refgenie.org) 1.0 or newer. Install it,
point it at a folder, and initialize:

```console
pip install "refgenie>=1.0.0a3"
export REFGENIE_HOME_PATH=/path/to/your_refgenie_home
refgenie init
```

PEPATAC 0.15 requires refgenie 1.0 (version 1.0.0a3 or newer). It does not
work with refgenie 0.12 or 0.13; if you need those, use PEPATAC 0.14.

Add the `export` line to your `.bashrc` or `.profile` so it persists. Then
download the assets you need, replacing `hg38` if you use another assembly:

```console
refgenie pull hg38/fasta hg38/bowtie2_index
```

`PEPATAC` also requires `fasta` and `bowtie2_index` assets for any pre-alignment genomes:

```console
refgenie pull rCRSd/fasta rCRSd/bowtie2_index
```

The TSS, blacklist and feature annotation files are not on the public asset
server yet. You can either name them in your PEP, or build them yourself; see
[Configure assets](assets.md) for both routes. If you used refgenie 0.12
before, that page also lists what changed.

### 5b: Download assets manually

If you prefer not to use `refgenie`, you can also download and construct assets manually.  The minimum required assets for a genome includes: 
 
 - a chromosome sizes file: a text file containing "chr" and "size" columns.
 - a [`bowtie2` genome index](http://bowtie-bio.sourceforge.net/bowtie2/manual.shtml#the-bowtie2-build-indexer).

Optional assets include: 
 
 - a TSS annotation file: a BED file containing "chr", "start", "end", "gene name", "score", and "strand" columns.
 - a region blacklist: e.g. [the ENCODE blacklist](https://github.com/Boyle-Lab/Blacklist)
 - a [genomic feature annotation file](annotation.md)

## 6. Confirm installation 

After setting up your environment to run `PEPATAC` with `conda`, you can confirm the pipeline is now executable with `conda` using the included `checkinstall` script. Activate the `pepatac` environment first. The script can either be run directly from the `pepatac/` repository...

```console
conda activate pepatac
./checkinstall
```

or from the web:
```console
curl -sSL https://raw.githubusercontent.com/databio/pepatac/master/checkinstall | bash
```

## 7: Use `looper` to run the sample processing pipeline

Start by running the example project (`test_config.yaml`) in the `examples/test_project/` folder. `PEPATAC` can utilize a project management tool called `looper` to run the sample-level pipeline across each sample in a project. Let's use the `-d` argument to first try a dry run, which will create job scripts for every sample in a project, but will not execute them:

If you are using `refgenie`, you can grab the path to the `--chrom-sizes` and `--genome-index` files as follows:
```console
refgenie seek hg38/fasta.chrom_sizes
refgenie seek hg38/bowtie2_index
refgenie seek rCRSd/bowtie2_index
```

Alternatively, if you are *not* using `refgenie`, you can still grab premade `--chrom-sizes` and `--genome-index` files from the `refgenie` servers. `Refgenie` uses algorithmically derived genome digests under-the-hood to unambiguously define genomes. That's what you'll see being used in the example below when we manually download these assets. Therefore, `2230c535660fb4774114bfa966a62f823fdb6d21acf138d4` is the digest for the human readable alias, "hg38", and `94e0d21feb576e6af61cd2a798ad30682ef2428bb7eabbb4` is the digest for "rCRSd."
```console
wget -O hg38.fasta.tgz http://rg.databio.org/v3/assets/archive/2230c535660fb4774114bfa966a62f823fdb6d21acf138d4/fasta?tag=default
wget  -O hg38.bowtie2_index.tgz http://rg.databio.org/v3/assets/archive/2230c535660fb4774114bfa966a62f823fdb6d21acf138d4/bowtie2_index?tag=default
wget  -O rCRSd.bowtie2_index.tgz http://refgenomes.databio.org/v3/assets/archive/94e0d21feb576e6af61cd2a798ad30682ef2428bb7eabbb4/bowtie2_index?tag=default
```

Then, extract these files:
```console
tar xvf hg38.fasta.tgz
tar xvf hg38.bowtie2_index.tgz 
tar xvf rCRSd.bowtie2_index.tgz
```

From the `pepatac/` repository folder (using the manually downloaded genome assets):
```console
looper run -d examples/test_project/test_config.yaml
```

If that looked good, let's actually run the example by taking out the `-d` flag:
```console
looper run examples/test_project/test_config.yaml
```

There are lots of other cool things you can do with `looper`, like dry runs, report results, check on pipeline run status, clean intermediate files to save disk space, lump multiple samples into one job, and more. For details, consult the [looper docs](http://looper.databio.org/).

## 8: Use `looper` to run the project level pipeline

`PEPATAC` also includes a project-level processing pipeline to do things like:

 - [Plot alignment statistics](files/examples/gold/summary/gold_alignmentPercent.pdf) for all samples in the project together for easy visualization
 - [Plot TSS enrichment scores](files/examples/gold/summary/gold_TSSEnrichment.pdf) for all the samples in the project in a single figure
 - [Produce a consensus peak set](consensus_peaks.md) for the project
 - [Produce a count table](count_table.md) using the consensus peak set for all the samples in a project

From the `pepatac/` repository folder (using the manually downloaded genome assets):
```console
looper runp examples/test_project/test_config.yaml
```

This should take < a minute on the test sample and will generate a `summary/` directory containing project level output in the parent project directory. In this small example, there won't be a consensus peak set or count table because it is only a single sample. To see more, you can [run through the extended tutorial](tutorial.md) to see this in action.
