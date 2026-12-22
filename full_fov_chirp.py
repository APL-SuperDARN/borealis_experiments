#!/usr/bin/python3

"""
full_fov_chirp
~~~~~~~~~~~~~~
Full-FOV widebeam experiment with LFM pulse compression and real-time IF-stage
matched filtering, preserving simultaneous multi-beam RX and standard
ACF/XCF/ACFINT output (SDARN-66).
"""

import borealis_experiments.superdarn_common_fields as scf
from borealis_experiments.full_fov import rx_phase_pattern
from utils import decimation_scheme as dm
from utils.experiment_prototype import ExperimentPrototype


class FullFOVChirp(ExperimentPrototype):
    cpid = 3829

    def __init__(self, **kwargs):
        """
        kwargs:

        freq: int
            Operating frequency in kHz. Defaults to ``scf.COMMON_MODE_FREQ_1``.
        pulse_len: int
            Transmit LFM pulse length in microseconds. Defaults to 500 us.
        range_sep: float
            Compressed range-gate separation in km (15 or 45). Defaults to 15 km.
        lfm_bandwidth_hz: float
            LFM chirp sweep bandwidth in Hz. Defaults to ``3e5 / (2 * range_sep)``
            (10 kHz for 15 km, 3.333 kHz for 45 km).
        lfm_sweep: str
            Sweep direction, ``"up"`` or ``"down"``. Defaults to ``"up"``.
        lfm_window: str
            RX matched-filter sidelobe window, ``"rect"`` or ``"hamming"``.
            Defaults to ``"hamming"`` for reduced sidelobe leakage.
        num_ranges: int
            Number of range gates. Defaults to 225 for 15 km (75 for 45 km).
        intt: float
            Integration time in ms. Defaults to ``scf.INTT_MS``.
        """
        freq = int(kwargs.get("freq", scf.COMMON_MODE_FREQ_1))
        pulse_len = int(kwargs.get("pulse_len", 500))
        range_sep = float(kwargs.get("range_sep", 15.0))
        output_sample_rate = 3.0e5 / (2.0 * range_sep)
        lfm_bandwidth_hz = float(kwargs.get("lfm_bandwidth_hz", output_sample_rate))
        lfm_sweep = str(kwargs.get("lfm_sweep", "up")).lower()
        lfm_window = str(kwargs.get("lfm_window", "hamming")).lower()
        default_num_ranges = 225 if range_sep <= 20.0 else scf.STD_NUM_RANGES
        num_ranges = int(kwargs.get("num_ranges", default_num_ranges))
        intt_ms = float(kwargs.get("intt", scf.INTT_MS))

        decimation_scheme = dm.create_lfm_scheme(
            output_sample_rate=output_sample_rate,
            lfm_bandwidth_hz=lfm_bandwidth_hz,
        )

        comment = (
            f"LFM full_fov_chirp; pulse_len={pulse_len}us; range_sep={range_sep}km; "
            f"bw={lfm_bandwidth_hz:.1f}Hz; sweep={lfm_sweep}; window={lfm_window}"
        )
        super().__init__(comment_string=comment)

        self.add_slice(
            {
                "pulse_sequence": scf.SEQUENCE_7P,
                "tau_spacing": scf.TAU_SPACING_7P,
                "pulse_len": pulse_len,
                "num_ranges": num_ranges,
                "first_range": scf.STD_FIRST_RANGE,
                "intt": intt_ms,
                "beam_angle": scf.STD_BEAM_ANGLES,
                "rx_beam_order": [[i for i in range(len(scf.STD_BEAM_ANGLES))]],
                "tx_beam_order": [0],
                "tx_antenna_pattern": scf.easy_widebeam,
                "rx_antenna_pattern": rx_phase_pattern,
                "freq": freq,
                "pulse_waveform": "lfm",
                "pulse_waveform_bandwidth": lfm_bandwidth_hz,
                "pulse_waveform_sweep": lfm_sweep,
                "pulse_waveform_window": lfm_window,
                "decimation_scheme": decimation_scheme,
                "acf": True,
                "xcf": True,
                "acfint": True,
            }
        )
