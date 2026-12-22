#!/usr/bin/python3

"""
normalsound_chirp
~~~~~~~~~~~~~~~~~
LFM pulse-compressed variant of normalsound, mirroring the US-SuperDARN / PSU
``normalsound_usrp_chirp`` mode (500 us LFM pulses compressed to 15 km range gates
with 10 kHz chirp bandwidth and real-time IF-stage matched filtering).
"""

import itertools

import borealis_experiments.superdarn_common_fields as scf
from utils import decimation_scheme as dm
from utils.experiment_prototype import ExperimentPrototype


class NormalSoundChirp(ExperimentPrototype):
    cpid = 3827

    def __init__(self, **kwargs):
        """
        kwargs:

        freq: int
            Common-mode operating frequency in kHz. Defaults to ``scf.COMMON_MODE_FREQ_1``.
        pulse_len: int
            Transmit LFM pulse length in microseconds. Defaults to 500 us (matching PSU chirp).
        range_sep: float
            Compressed range-gate separation in km (15 or 45). Defaults to 15 km.
        lfm_bandwidth_hz: float
            LFM chirp sweep bandwidth in Hz. Defaults to ``c / (2 * range_sep)`` (10 kHz for 15 km).
        lfm_sweep: str
            Sweep direction, ``"up"`` or ``"down"``. Defaults to ``"up"``.
        lfm_window: str
            RX matched-filter sidelobe window, ``"rect"`` or ``"hamming"``. Defaults to ``"rect"``.
        num_ranges: int
            Number of range gates. Defaults to 225 for 15 km (75 for 45 km).
        """
        freq = int(kwargs.get("freq", scf.COMMON_MODE_FREQ_1))
        pulse_len = int(kwargs.get("pulse_len", 500))
        range_sep = float(kwargs.get("range_sep", 15.0))
        # Nominal SuperDARN gate duration: 300 us for 45 km, 100 us for 15 km (c = 3e8 m/s nominal)
        output_sample_rate = 3.0e5 / (2.0 * range_sep)
        default_bw = output_sample_rate
        lfm_bandwidth_hz = float(kwargs.get("lfm_bandwidth_hz", default_bw))
        lfm_sweep = str(kwargs.get("lfm_sweep", "up")).lower()
        lfm_window = str(kwargs.get("lfm_window", "rect")).lower()
        default_num_ranges = 225 if range_sep <= 20.0 else scf.STD_NUM_RANGES
        num_ranges = int(kwargs.get("num_ranges", default_num_ranges))

        decimation_scheme = dm.create_lfm_scheme(
            output_sample_rate=output_sample_rate,
            lfm_bandwidth_hz=lfm_bandwidth_hz,
        )

        sounding_beams = [0, 2, 4, 6, 8, 10, 12, 14, 1, 3, 5, 7, 9, 11, 13, 15]
        beam_nums = []
        freq_nums = []
        for b, f in itertools.product(sounding_beams, range(len(scf.SOUNDING_FREQS))):
            beam_nums.append(b)
            freq_nums.append(f)

        freqrange = (max(scf.SOUNDING_FREQS) - min(scf.SOUNDING_FREQS)) / 2
        centerfreq = min(scf.SOUNDING_FREQS) + freqrange
        if scf.config.site_id == "wal":
            centerfreq = 12150

        common_intt_ms = 3000
        sounding_scanbound_spacing = 1.5  # seconds
        sounding_intt_ms = sounding_scanbound_spacing * 1.0e3 - 100
        sounding_scanbound = [48 + i * sounding_scanbound_spacing for i in range(8)]

        lfm_fields = {
            "pulse_sequence": scf.SEQUENCE_8P,
            "tau_spacing": scf.TAU_SPACING_8P,
            "pulse_len": pulse_len,
            "num_ranges": num_ranges,
            "first_range": scf.STD_FIRST_RANGE,
            "beam_angle": scf.STD_BEAM_ANGLES,
            "txctrfreq": centerfreq,
            "rxctrfreq": centerfreq,
            "pulse_waveform": "lfm",
            "pulse_waveform_bandwidth": lfm_bandwidth_hz,
            "pulse_waveform_sweep": lfm_sweep,
            "pulse_waveform_window": lfm_window,
            "decimation_scheme": decimation_scheme,
            "acf": True,
            "xcf": True,
            "acfint": True,
            "lag_table": scf.STD_8P_LAG_TABLE,
        }

        common_slice = {
            **lfm_fields,
            "intt": common_intt_ms,
            "tx_beam_order": scf.STD_BEAM_ORDER,
            "rx_beam_order": scf.STD_BEAM_ORDER,
            "scanbound": scf.easy_scanbound(common_intt_ms, scf.STD_BEAM_ORDER),
            "freq": freq,
        }

        sounding_slice = {
            **lfm_fields,
            "intt": sounding_intt_ms,
            "tx_beam_order": beam_nums,
            "rx_beam_order": beam_nums,
            "scanbound": sounding_scanbound,
            "freq": scf.SOUNDING_FREQS,
            "freq_order": freq_nums,
        }

        comment = (
            f"LFM normalsound_chirp; pulse_len={pulse_len}us; range_sep={range_sep}km; "
            f"bw={lfm_bandwidth_hz:.1f}Hz; sweep={lfm_sweep}; window={lfm_window}"
        )
        super().__init__(comment_string=comment)
        self.add_slice(common_slice)
        self.add_slice(sounding_slice, {0: "SCAN"})
