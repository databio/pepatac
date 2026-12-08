# Run <img src="../img/pepatac_logo_black.svg" alt="PEPATAC" class="img-fluid" style="max-height:35px; margin-top:-15px; margin-bottom:-10px"> with a multiple container manager.

We have a solution to run the pipeline using containers that reduces the installation burden.

In addition to cloning the `PEPATAC` repository, this requires the installation and configuration of a single python package, our [multi-container environment manager `bulker`](https://bulker.databio.org/en/latest/). We support using `bulker` for a few reasons: 

1. It simplifies container use by wrapping the complexities of `docker` or `singularity` calls so that you can use a containerized program without even realizing you're using a container. You can call a program at the command line the same as your would *without* using bulker.
2. Similar to a dockerfile, you can distribute sets of tools *but* as a separate set of containers, not a single, unwieldy, and monolithic container.
3. Since `bulker` commands behave like native commands, a workflow becomes automatically containerized with bulker.
4. Finally, this makes bulker environments very portable, since the only requirement for native-like command use is `docker` or `singularity`.

## Running `PEPATAC` using `bulker`

### 1. Clone the `PEPATAC` pipeline

```console
git clone https://github.com/databio/pepatac.git
```

### 2. Install python package requirements

`bulker` (next step) provides the bioinformatics tools (bowtie2, samtools, macs3, etc.) via containers, but `pepatac.py` itself is a Python script that needs its own deps (`pypiper`, `looper`, `refgenconf`, etc.). Install those into a Python 3.8+ environment:

```console
pip install -r pepatac/requirements.txt
```

### 3. Get genome assets

We [recommend `refgenie` to manage all required and optional genome assets](run-bulker.md#2a-initialize-refgenie-and-download-assets). However, [`PEPATAC` can also accept file paths to any of the assets](run-bulker.md#2b-download-assets).

#### 3a. Initialize `refgenie` and download assets

`PEPATAC` can utilize [`refgenie`](http://refgenie.databio.org/) assets. Because assets are user-dependent, these files must still exist outside of a container system. Therefore, we need to [install and initialize a refgenie config file.](http://refgenie.databio.org/en/latest/install/). For example:

```console
pip install "refgenie>=0.13.0,<1.0.0"
export REFGENIE=/path/to/your_genome_folder/genome_config.yaml
refgenie init -c $REFGENIE
```

PEPATAC 0.14 uses the legacy refgenie line: refgenie 0.12 or 0.13, read through `refgenconf`. Genome folders made by either version work. Install the 0.13 command-line tool as shown; refgenie 0.12.1 cannot run alongside the `refgenconf` 0.13.1 that PEPATAC needs, and refgenie 1.0 is not supported until PEPATAC 0.15.

Add the `export REFGENIE` line to your `.bashrc` or `.profile` to ensure it persists. 

Next, pull the assets you need. Replace `hg38` in the example below if you need to use a different genome assembly. If these assets are not available automatically for your genome of interest, then you'll need to [build them](annotation.md).

```console
refgenie pull hg38/fasta hg38/bowtie2_index hg38/refgene_anno hg38/ensembl_gtf hg38/ensembl_rb
refgenie build hg38/feat_annotation
```

`PEPATAC` also requires a `bowtie2_index` *and* a `fasta` asset for any pre-alignment genome — pulling only the index will cause a `TypeError: 'NoneType' object is not iterable` from refgenconf's pre-submit hook (it iterates all registered assets for all genomes and fails on partial pulls):

```console
refgenie pull rCRSd/bowtie2_index rCRSd/fasta
```

If you use other prealignment genomes (e.g. `human_repeats`), pull both assets for each.

#### 3b. Download assets manually

If you prefer not to use `refgenie`, you can also download and construct assets manually.  The minimum required assets for a genome includes: 
 
- a chromosome sizes file: a text file containing "chr" and "size" columns.
- a [`bowtie2` genome index](http://bowtie-bio.sourceforge.net/bowtie2/manual.shtml#the-bowtie2-build-indexer).

Optional assets include:  

- a TSS annotation file: a BED file containing "chr", "start", "end", "gene name", "score", and "strand" columns.
- a region blacklist: e.g. [the ENCODE blacklist](https://github.com/Boyle-Lab/Blacklist)
- a [genomic feature annotation file](annotation.md)

### 4. Install and configure `bulker`

Check out [the `bulker` setup guide to install bulker](https://bulker.databio.org/en/latest/install/) on your system. It is a straightforward python package with a few configuration steps required prior to use with `PEPATAC`.

### 5. Load the `PEPATAC` crate

We've already produced a `bulker` crate for `PEPATAC` that bundles all software needed to run the pipeline.  Pre-cache this crate directly from the [`bulker registry`](http://hub.bulker.io/) (container images are pulled on first use):
```console
bulker crate install databio/pepatac:1.1.4
```

### 6. Activate the `PEPATAC` crate

Now that we've loaded the `PEPATAC` crate, we need to activate that specific crate so its included tools are available.
```console

bulker activate databio/pepatac:1.1.4

```
Now, you can run any of the commands in the crate as if they were natively installed, **but they're actually running in containers**!

If you also use R outside the container, keep it from leaking in. The container mounts your home directory and passes your environment through, so its `R` still reads `~/.Renviron`, `~/.Rprofile` and `R_LIBS*` variables. If those point at your own R library, the container's `R` loads packages built for a different R, and the pipeline's R steps fail with an error like `unable to load shared object ... stringi.so`. Before running the pipeline, tell R to skip your personal settings:
```console
export R_ENVIRON_USER=/dev/null R_PROFILE_USER=/dev/null
unset R_LIBS R_LIBS_USER R_LIBS_SITE
Rscript -e '.libPaths()'    # should list only the container's libraries
```
Also deactivate any `conda` environment before `bulker activate`, so its tools don't take priority over the crate's.

### 7. Confirm installation 

After setting up your environment to run `PEPATAC` with `bulker`, you can confirm the pipeline is now executable with `bulker` using the included `checkinstall` script.  This can either be run directly from the `pepatac/` repository...

```console
./checkinstall
```

or from the web:
```console
curl -sSL https://raw.githubusercontent.com/databio/pepatac/checkinstall | bash
```

### 8. Run the sample-level pipeline

Now we simply run the pipeline like you would with a native installation, but we wouldn't have needed to install any additional tools!

#### Run the pipeline at the command line

If you are using `refgenie`, you can grab the path to the `--chrom-sizes` and `--genome-index` files as follows:
```console
refgenie seek hg38/fasta.chrom_sizes
refgenie seek hg38/bowtie2_index.dir
refgenie seek rCRSd/bowtie2_index.dir
```

Each `refgenie seek` call prints a path on stdout — those paths plug into `pepatac.py` as the values of `--chrom-sizes`, `--genome-index`, and `--prealignment-index` (respectively). You can either copy-paste them or substitute them inline with `$(refgenie seek ...)`:

```console
pipelines/pepatac.py --single-or-paired paired \
  --prealignment-index rCRSd=$(refgenie seek rCRSd/bowtie2_index.dir) \
  --genome hg38 \
  --genome-index $(refgenie seek hg38/bowtie2_index.dir) \
  --chrom-sizes $(refgenie seek hg38/fasta.chrom_sizes) \
  --sample-name test1 \
  --input examples/data/test1_r1.fastq.gz \
  --input2 examples/data/test1_r2.fastq.gz \
  --genome-size hs \
  -O $HOME/pepatac_test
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
pipelines/pepatac.py --single-or-paired paired \
  --prealignment-index rCRSd=default/94e0d21feb576e6af61cd2a798ad30682ef2428bb7eabbb4 \
  --genome hg38 \
  --genome-index default/2230c535660fb4774114bfa966a62f823fdb6d21acf138d4 \
  --chrom-sizes default/2230c535660fb4774114bfa966a62f823fdb6d21acf138d4.chrom.sizes \
  --sample-name test1 \
  --input examples/data/test1_r1.fastq.gz \
  --input2 examples/data/test1_r2.fastq.gz \
  --genome-size hs \
  -O $HOME/pepatac_test
```

With a single processor, this will take 20-30 minutes to complete. 

#### Run the pipeline using looper

Since `bulker` automatically directs any calls to required software to instead be executed in containers, we can just run our project the exact same way we would when we installed everything natively!

The example looper config at `examples/test_project/.looper_test.yaml` references two environment variables — `$CODE` (the parent of your `pepatac/` clone) and `$PROCESSED` (where output should land). Set both before running `looper`:

```console
export CODE=/path/to/parent/of/pepatac
export PROCESSED=/path/to/output/directory
```

Add these to your `.bashrc` (or equivalent) if you want them to persist across sessions.

**Run the pipeline with looper and refgenie**
```console
looper run -c examples/test_project/.looper_test.yaml
```

**Run the pipeline with looper and manual asset specifications**
Modify `examples/test_project/.looper_test.yaml` such that `pep_config: test_pep_config.yaml`
```console
looper run -c examples/test_project/.looper_test.yaml
```

### 8: Run the project level pipeline

`PEPATAC` also includes a project-level processing pipeline to do things like:

 - [Plot alignment statistics](files/examples/gold/summary/gold_alignmentPercent.pdf) for all samples in the project together for easy visualization
 - [Plot TSS enrichment scores](files/examples/gold/summary/gold_TSSEnrichment.pdf) for all the samples in the project in a single figure
 - [Produce a consensus peak set](consensus_peaks.md) for the project
 - [Produce a count table](count_table.md) using the consensus peak set for all the samples in a project

From the `pepatac/` repository folder (using the manually downloaded genome assets):
```console
looper runp -c examples/test_project/.looper_test.yaml
```

This should take < a minute on the test sample and will generate a `summary/` directory containing project level output in the parent project directory. In this small example, there won't be a consensus peak set or count table because it is only a single sample. To see more, you can [run through the extended tutorial](tutorial.md) to see this in action.
