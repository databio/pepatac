#!/usr/bin/env python3
"""
PEPATAC Collator - ATAC-seq project-level pipeline 
"""

__author__ = ["Jason Smith", "Michal Stolarczyk"]
__email__ = "jasonsmith@virginia.edu"
__version__ = "0.14.0"

from argparse import ArgumentParser
import os
import sys
import pypiper
import peppy
from peppy.utils import load_yaml
import yaml
from ubiquerg import VersionInHelpParser

def tool_path(tool_name):
    """
    Return the path to a tool used by this pipeline.

    :param str tool_name: name of the tool (e.g., a script file_name)
    :return str: real, absolute path to tool (expansion and symlink resolution)
    """

    return os.path.join(os.path.dirname(os.path.dirname(__file__)),
                        "tools", tool_name)


def report_file_link(pm, key, path, title=None):
    """
    Report a file output as a link, with no thumbnail.

    Mirrors the helper of the same name in pepatac.py; see there for why path
    results are reported as objects rather than plain strings.

    :param pypiper.PipelineManager pm: pipeline manager reporting the result
    :param str key: result name, as declared in the output schema
    :param str path: path to the reported file
    :param str title: link text; defaults to the result name
    """
    pm.pipestat.report(
        values={key: {"path": path, "title": str(title or key)}},
        record_identifier=pm.pipestat_record_identifier,
        force_overwrite=True,
    )


def parse_arguments():
    """
    Creat parser instance and parse command-line arguments passed to the pipeline

    :return argparse.Namespace: parsed arguments namespace
    """
    parser = VersionInHelpParser(prog="PEPATAC_collator",
        description='PEPATAC collator' , version=__version__)
    parser = pypiper.add_pypiper_args(parser, groups=['pypiper', 'looper', 'common', 'pipestat'])
    parser.add_argument("-n", "--name",
                        help="Name of the project to use.", type=str)
    parser.add_argument("-r", "--results",
                        help="Output results sub directory path.", type=str)
    parser.add_argument("--skip-consensus", action='store_true',
                        dest="skip_consensus", default=False,
                        help="Do not calculate consensus peaks.")
    parser.add_argument("--skip-table", action='store_true',
                        dest="skip_table", default=False,
                        help="Do not calculate peak counts table.")
    parser.add_argument("--poverlap", action='store_true',
                        dest="poverlap", default=False,
                        help="Calculate the percentage overlap of reads " +
                             "in peaks for the counts table.")
    parser.add_argument("--normalized", action='store_true',
                        dest="normalized", default=False,
                        help="Use normalized read counts in peak table.")
    parser.add_argument("-m", "--cutoff", default=2,
                        help="Only keep peaks present in at least this " +
                             "number of samples.")
    parser.add_argument("-s", "--min-score", default=None,
                        help="A minimum peak score to keep an individual "
                             "peak. If unset, the summarizer's method-aware "
                             "default applies (5 for legacy; 0 for "
                             "reproducible, so reproducibility gates inclusion "
                             "instead of a hard score floor).")
    parser.add_argument("-l", "--min-olap", default=1,
                        help="A minimum number of overlapping bases to " +
                             "defined peaks as overlapping.")
    parser.add_argument("--consensus-method", default=None,
                        choices=["legacy", "reproducible"],
                        help="Consensus peak method passed to the Python "
                             "summarizer (default: its own default, "
                             "'reproducible'). 'legacy' reproduces prior "
                             "consensus peak sets.")
    parser.add_argument("--repro-cutoff", default=None,
                        help="reproducible method: minimum fraction of samples "
                             "a peak must be called in to be kept regardless of "
                             "score (default 0.6).")
    parser.add_argument("--recenter", action="store_true", default=False,
                        help="reproducible method: recenter off-center "
                             "consensus peaks onto their signal max (off by "
                             "default).")
    parser.add_argument("--distinct", default=None,
                        choices=["none", "drop", "trim"],
                        help="reproducible method: how to remove overlaps "
                             "between consensus peaks (default: the Python "
                             "summarizer's own default, 'drop').")
    parser.add_argument("--frip-ref-peaks", default=None,
                        dest="frip_ref_peaks", type=str,
                        help="Path to a reference peak set (narrowPeak/BED) "
                             "to use for the project count table instead of "
                             "the computed consensus peaks.")
    parser.add_argument("--summarizer", default="python",
                        choices=["python", "R"],
                        help="Summarizer implementation to use (default: python)")
    args = parser.parse_args()
    return args


def main():
    args = parse_arguments()

    outfolder = os.path.abspath(os.path.join(args.output_parent, "summary"))
    
    # A summary is built from every sample, so there is nothing to continue:
    # it is always rebuilt.
    resume_ignored = args.resume
    args.resume = False
    args.force = True

    pm = pypiper.PipelineManager(name="PEPATAC", outfolder=outfolder,
                                 pipestat_record_identifier="summary",
                                 pipestat_pipeline_type="project",
                                 args=args, version=__version__)
    if resume_ignored:
        pm.info("--resume is ignored here: the summary is always rebuilt.")

    pm.debug(f"\nargs: {args}\n")

    project = peppy.Project(args.config_file)
    project_stats_file = os.path.join(args.output_parent, f"{project.name}_stats_summary.yaml")
    # A sample that never ran, or that failed before reporting anything, has
    # no stats.yaml. Summarize the samples that do have one and name the rest,
    # rather than failing the whole project-level run.
    stats_yaml_files = []
    sample_names = []
    missing = []
    for sample in project.sample_table.sample_name:
        pm.debug(f"sample name: {sample}")
        stats_yaml = os.path.join(args.results, sample, "stats.yaml")
        if not os.path.isfile(stats_yaml):
            missing.append(sample)
            continue
        sample_names.append(sample)
        stats_yaml_files.append(stats_yaml)
    for sample in missing:
        pm.info(f"No stats.yaml for '{sample}'; leaving it out of the summary.")

    yaml_dict = None
    skipped = []
    for sample_name, stats_yaml in zip(sample_names, stats_yaml_files):
        yaml_tmp = load_yaml(stats_yaml)
        try:
            sample_stats = yaml_tmp['PEPATAC']['sample'][sample_name]
        except (KeyError, TypeError):
            skipped.append(sample_name)
            pm.info(f"No PEPATAC results for '{sample_name}' in {stats_yaml}; "
                    "leaving it out of the summary.")
            continue
        if yaml_dict is None:
            yaml_dict = yaml_tmp
        yaml_dict['PEPATAC']['sample'][sample_name] = sample_stats

    if yaml_dict is None:
        pm.fail_pipeline(RuntimeError(
            "No sample has usable results in "
            f"{os.path.join(args.results, '<sample>', 'stats.yaml')}. "
            "Run the sample pipeline before the project pipeline."))

    summarized = [s for s in sample_names if s not in skipped]
    num_samples = len(summarized)
    with open(project_stats_file, 'w') as file:
        yaml.dump(yaml_dict, file)
    print(f"Summary (n={num_samples}: {project_stats_file})")

    if args.summarizer == "python":
        # pepatac_summarizer is a path-based package under tools/ (no
        # setup.py), so it is only importable when tools/ is on PYTHONPATH.
        # Put it there for the subprocess so `runp` is self-contained.
        tools_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                                 "tools")
        cmd = (f"PYTHONPATH={tools_dir}:$PYTHONPATH python -m pepatac_summarizer "
               f"{args.config_file} {args.output_parent} "
               f"{args.results} --cutoff {args.cutoff} "
               f"--min-olap {args.min_olap}")
        # Only forward --min-score when explicitly set, so the summarizer's
        # method-aware default (0 for reproducible, 5 for legacy) applies.
        if args.min_score is not None:
            cmd += f" --min-score {args.min_score}"
        if args.consensus_method is not None:
            cmd += f" --consensus-method {args.consensus_method}"
        if args.repro_cutoff is not None:
            cmd += f" --repro-cutoff {args.repro_cutoff}"
        if args.recenter:
            cmd += " --recenter"
        if args.distinct is not None:
            cmd += f" --distinct {args.distinct}"
    else:
        # The R summarizer has no reproducible method; keep the historical
        # score floor of 5 when unset.
        r_min_score = args.min_score if args.min_score is not None else 5
        cmd = (f"Rscript {tool_path('PEPATAC_summarizer.R')} "
               f"{args.config_file} {args.output_parent} "
               f"{args.results} {args.cutoff} {r_min_score} {args.min_olap}")
    if args.force:
        cmd += " --new-start"
    if args.skip_consensus:
        cmd += " --skip-consensus"
    if args.skip_table:
        cmd += " --skip-table"
    if args.poverlap:
        cmd += " --poverlap"
    if args.normalized:
        cmd += " --normalized"
    if args.frip_ref_peaks:
        cmd += " --frip-ref-peaks " + os.path.abspath(args.frip_ref_peaks)

    complexity_file = os.path.join(
        outfolder, f"{args.name}_libComplexity.pdf")
    complexity_thumbnail = os.path.join(
        outfolder, f"{args.name}_libComplexity.png")
    
    alignment_percent_file = os.path.join(
        outfolder, f"{args.name}_alignmentPercent.pdf")
    alignment_percent_thumbnail = os.path.join(
        outfolder, f"{args.name}_alignmentPercent.png")

    alignment_raw_file = os.path.join(
        outfolder, f"{args.name}_alignmentRaw.pdf")
    alignment_raw_thumbnail = os.path.join(
        outfolder, f"{args.name}_alignmentRaw.png")

    TSS_enrichment_file = os.path.join(
        outfolder, f"{args.name}_TSSEnrichment.pdf")
    TSS_enrichment_thumbnail = os.path.join(
        outfolder, f"{args.name}_TSSEnrichment.png")
    
    for genome in project.sample_table.genome.unique():
        pm.debug(f"genome: {genome}")
        consensus_peaks_file = os.path.join(
            outfolder, f"{args.name}_{genome}_consensusPeaks.narrowPeak")
        pm.debug(f"consensus_peaks_file: {consensus_peaks_file}")
        peak_coverage_file = os.path.join(
            outfolder, f"{args.name}_{genome}_peaks_coverage.tsv")
        pm.debug(f"peak_coverage_file(s): {peak_coverage_file}")

    pm.run(cmd, [complexity_file, consensus_peaks_file, peak_coverage_file])

    # For pypiper's report object, anchor image = thumbnail path
    pm.report_object("Library_complexity", complexity_file,
                     anchor_image=complexity_thumbnail)
    pm.report_object("alignment_percent_file", alignment_percent_file,
                     anchor_image=alignment_percent_thumbnail)
    pm.report_object("alignment_raw_file", alignment_raw_file,
                     anchor_image=alignment_raw_thumbnail)
    pm.report_object("TSS_enrichment", TSS_enrichment_file,
                     anchor_image=TSS_enrichment_thumbnail)

    # The consensus peaks and counts table are text files, not plots. The
    # schema types them as object_type: file and requires only path and title,
    # and nothing renders a thumbnail for them, so link them directly.
    # report_object() cannot do this: it always sets thumbnail_path, and a
    # None thumbnail fails schema validation.
    report_file_link(pm, "consensus_peaks_file", consensus_peaks_file,
                     "Consensus peaks")
    report_file_link(pm, "counts_table", peak_coverage_file,
                     "Project peak coverage file")

    pm.stop_pipeline()


if __name__ == '__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("Pipeline aborted.")
        sys.exit(1)
