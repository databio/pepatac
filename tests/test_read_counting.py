"""Tests for the paired-end read and pair accounting.

PEPATAC reports several numbers that count alignment records, both mates of a
pair included, and several that count pairs. Mixing the two silently produces
numbers that look plausible and are wrong by a factor of two, so these are the
conversions that keep them in step.
"""

import os
import sys

import pytest

TEST_PATH = os.path.dirname(__file__)
sys.path.append(os.path.join(TEST_PATH, "..", "pipelines"))
sys.path.append(os.path.join(TEST_PATH, "..", "tools"))

from bamQC import is_mitochondrial
from pepatac import (
    duplicates_as_reads,
    prealignment_aligned_reads,
    preseq_count_filter,
    preseq_input,
)


class TestDuplicatesAsReads:
    """Duplicate counts must reach Dedup_aligned_reads in reads.

    Dedup_aligned_reads is Aligned_reads minus the duplicate count, and
    Aligned_reads counts both mates, so the duplicate count has to as well.
    The deduplicators disagree on the unit they report.
    """

    @pytest.mark.parametrize("deduplicator", ["samblaster", "picard"])
    def test_pair_counting_deduplicators_are_doubled_when_paired(
            self, deduplicator):
        # samblaster reports duplicate "read ids" (templates) and picard's
        # READ_PAIR_DUPLICATES column reports pairs: one per duplicate pair.
        assert duplicates_as_reads(2, deduplicator, True) == 4

    def test_samtools_already_counts_both_mates(self):
        # samtools markdup's DUPLICATE TOTAL counts reads. Measured: one
        # duplicate pair in a four-read BAM gives DUPLICATE TOTAL 2, and
        # markdup -r removes 2 reads.
        assert duplicates_as_reads(2, "samtools", True) == 2

    @pytest.mark.parametrize(
        "deduplicator", ["samblaster", "picard", "samtools"])
    def test_single_end_is_never_converted(self, deduplicator):
        # With no mates, every deduplicator's count is already in reads.
        assert duplicates_as_reads(7, deduplicator, False) == 7

    def test_unknown_deduplicator_follows_the_samblaster_fallback(self):
        # post_dup_aligned_reads parses an unrecognized deduplicator's log
        # with the samblaster pattern, so it arrives in the same unit.
        assert duplicates_as_reads(3, "something-else", True) == 6

    def test_dedup_aligned_reads_adds_up_for_a_paired_sample(self):
        # The case this guards: samblaster removed 2 of 1273 read ids from a
        # sample with 2501 aligned reads. PEPATAC reported Duplicate_reads 2
        # and Dedup_aligned_reads 2499; both mates of both pairs are gone, so
        # the figures are 4 and 2497.
        aligned_reads = 2501
        reported_by_samblaster = 2
        duplicate_reads = duplicates_as_reads(
            reported_by_samblaster, "samblaster", True)
        assert duplicate_reads == 4
        assert aligned_reads - duplicate_reads == 2497


class TestPreseq:
    """The complexity curve and its depth marker must be in the same unit."""

    def test_paired_end_curve_and_marker_count_fragments(self, tmp_path):
        missing = str(tmp_path / "counts.txt")
        assert preseq_input(True, "x.bam", missing) == "-P -B x.bam"
        assert preseq_count_filter(True) == "-c -F 4 -f 64"

    def test_single_end_curve_and_marker_count_reads(self, tmp_path):
        missing = str(tmp_path / "counts.txt")
        assert preseq_input(False, "x.bam", missing) == "-B x.bam"
        assert preseq_count_filter(False) == "-c -F 4"

    @pytest.mark.parametrize("paired_end", [True, False])
    def test_gtars_counts_replace_the_bam(self, paired_end, tmp_path):
        counts = tmp_path / "counts.txt"
        counts.write_text("")  # an empty file is a failed run, not counts
        assert "-B x.bam" in preseq_input(paired_end, "x.bam", str(counts))
        counts.write_text("1\t10\n")
        assert preseq_input(paired_end, "x.bam", str(counts)) == (
            "-H " + str(counts))


class TestMitochondrialContigNames:
    """Both configured mitochondrial names have to be recognized.

    The test was written `('chrm' or 'rcrsd') in chrom.lower()`, which Python
    evaluates as `'chrm' in chrom.lower()`, so the second name never ran.
    """

    @pytest.mark.parametrize(
        "chrom", ["chrM", "ChrM", "chrMT", "ChrMT", "rCRSd", "rcrsd"])
    def test_mitochondrial_contigs_are_recognized(self, chrom):
        assert is_mitochondrial(chrom)

    @pytest.mark.parametrize("chrom", ["chr1", "chrX", "chr22", "chrUn_KI270302v1"])
    def test_nuclear_contigs_are_not(self, chrom):
        assert not is_mitochondrial(chrom)


class TestPrealignmentAlignedReads:
    """A prealignment runs bowtie2 on R1 alone, whatever the sample is."""

    def test_single_end_count_is_already_reads(self):
        assert prealignment_aligned_reads("1105", False) == 1105

    def test_paired_end_count_is_one_read_per_pair(self):
        assert prealignment_aligned_reads("1105", True) == 2210
