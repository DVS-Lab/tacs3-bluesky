#!/usr/bin/env python3
"""
Stop Signal Task with StarStim/NIC-2 sync support.

Pre-stimulation participant response version.

Task mechanics:
    - Go/stop-signal trial structure
    - SSD staircase
    - LSL synchronization
    - EEG recording
    - Run labeling
    - Duration/trial-count stop rules

Operator startup:
    - Subject ID: typed manually
    - Session Number: typed manually
    - Run: Beginning of visit or End of visit

Run behavior:
    - Beginning of visit runs for 450 seconds, end of visit for 300.
    - The first 300 seconds are the matched behavioral interval.
    - The task itself does not reveal stimulation condition/mode.

Output:
    Participant response CSV files are saved to the directory
    specified by:

        paths.pre_stimulation_responses_dir

    in config.json.

    If that setting is missing, the script falls back to:

        C:\\Users\\Public\\LAB PROJECTS\\Smith-Lab\\
        tacs3-bluesky\\stimulation\\
        pre-stimulation-participant-responses

    Output filename:

        sub-{subject}-{session}_task-SST_{pre-stim|post-stim}_{date-time}.csv

The stimulation frequency/condition is selected outside this script
and applied by the operator directly in NIC-2.
"""

from __future__ import annotations

import argparse
import csv
from datetime import datetime
import json
from pathlib import Path
from uuid import uuid4
import queue
import random
import time

import numpy as np

from eeg_lsl_recorder import (
    LSLEEGRecorder,
    save_recording_summary,
)

from task_markers import (
    LSLStimulationTrigger,
    TaskMarkerLogger,
)


try:
    from psychopy import core, event, gui, visual

    PSYCHOPY_AVAILABLE = True

except ImportError:  # pragma: no cover - operator dependency

    core = event = gui = visual = None

    PSYCHOPY_AVAILABLE = False


# ======================================================================
# HELPER FUNCTIONS
# ======================================================================

def normalize_id(
    value: str,
    prefix: str,
) -> str:
    """
    Remove a prefix such as sub- or ses- from an ID.
    """

    return (
        str(value)
        .replace(prefix, "")
        .strip()
    )


def load_config(
    config_path: str | Path | None = None,
) -> dict:
    """
    Load the JSON configuration file.
    """

    if config_path is None:

        config_path = (
            Path(__file__).resolve().parent
            / "config.json"
        )

    with Path(config_path).open(
        "r",
        encoding="utf-8",
    ) as handle:

        return json.load(handle)


# ======================================================================
# SST TASK
# ======================================================================

SST_SECONDS = {"pre-stim": 450, "post-stim": 300}
BLINK_PAGE = (
    "Keep looking at the center of the screen.\n\n"
    "If you can, blink during the pause after the arrow disappears. "
    "Blink normally whenever you need to.\n\n"
    "Press SPACE to continue."
)


class SSTTask:

    def __init__(
        self,
        config: dict,
        cli_args: argparse.Namespace,
    ):

        self.config = config

        self.cli_args = cli_args

        # --------------------------------------------------------------
        # TEST MODE
        # --------------------------------------------------------------

        self.test_mode = bool(
            cli_args.test_mode
        )

        self.auto_respond = bool(
            cli_args.auto_respond
            or self.test_mode
        )

        # --------------------------------------------------------------
        # SST CONFIGURATION
        # --------------------------------------------------------------

        sst_cfg = config.get(
            "sst",
            {},
        )

        self.stop_probability = float(
            sst_cfg.get(
                "stop_probability",
                0.3,
            )
        )

        self.stimulus_duration_sec = float(
            sst_cfg.get(
                "stimulus_duration_sec",
                1.5,
            )
        )

        self.initial_ssd_sec = float(
            sst_cfg.get(
                "initial_ssd_sec",
                0.25,
            )
        )

        self.ssd_step_sec = float(
            sst_cfg.get(
                "ssd_step_sec",
                0.05,
            )
        )

        self.min_ssd_sec = float(
            sst_cfg.get(
                "min_ssd_sec",
                0.05,
            )
        )

        self.max_ssd_sec = float(
            sst_cfg.get(
                "max_ssd_sec",
                0.9,
            )
        )

        self.isi_range_sec = tuple(
            sst_cfg.get(
                "isi_range_sec",
                [0.8, 2.5],
            )
        )

        self.iti_range_sec = tuple(
            sst_cfg.get(
                "iti_range_sec",
                [1.5, 4.0],
            )
        )

        self.target_trials = sst_cfg.get(
            "target_trials",
            200,
        )

        # --------------------------------------------------------------
        # RUN DURATION
        # --------------------------------------------------------------

        duration_minutes = float(
            cli_args.duration_minutes
            or config.get(
                "experiment",
                {},
            ).get(
                "run_duration_minutes",
                5,
            )
        )

        self.max_duration_seconds = (
            duration_minutes * 60.0
        )

        self.stop_rule = sst_cfg.get(
            "stop_rule",
            "duration_or_trials",
        )

        # --------------------------------------------------------------
        # MARKER CODES
        # --------------------------------------------------------------

        self.marker_codes = (
            config.get(
                "stimulation",
                {},
            ).get(
                "markers",
                {},
            )
        )

        # --------------------------------------------------------------
        # SUBJECT / SESSION / RUN
        # --------------------------------------------------------------

        self.subject_id: str | None = None

        self.session_id: str | None = None

        self.run_label: str | None = None

        self.sst_run_token = uuid4().hex
        self.finished_normally = False
        self.visit_phase: str = "pre-stim"

        self.date_label: str | None = None

        # --------------------------------------------------------------
        # DIRECTORIES
        # --------------------------------------------------------------

        self.data_dir: Path | None = None

        self.eeg_dir: Path | None = None

        self.qc_dir: Path | None = None

        self.logs_dir: Path | None = None

        self.pre_stimulation_responses_dir: Path | None = None

        # --------------------------------------------------------------
        # OUTPUT FILE
        # --------------------------------------------------------------

        self.pre_stimulation_response_path: (
            Path | None
        ) = None

        # --------------------------------------------------------------
        # TRIAL DATA
        # --------------------------------------------------------------

        self.results: list[dict] = []

        self.current_trial = 0

        self.ssd = self.initial_ssd_sec

        self.task_should_stop = False

        # --------------------------------------------------------------
        # RUN TIMING
        # --------------------------------------------------------------

        self.run_start_time: float | None = None

        self.run_start_task_time: float | None = None

        self.run_start_lsl_time: float | None = None

        self.run_end_task_time: float | None = None

        self.run_end_lsl_time: float | None = None

        # --------------------------------------------------------------
        # SAVING STATE
        # --------------------------------------------------------------

        self._saved = False

        self._marker_log_saved = False

        self.eeg_recording_saved = False

        # --------------------------------------------------------------
        # EVENT LOGGER
        # --------------------------------------------------------------

        self.event_logger = TaskMarkerLogger(
            config.get(
                "eeg_recording",
                {},
            ).get(
                "marker_stream_name",
                "LSLOutletStreamName-Markers",
            )
        )

        # --------------------------------------------------------------
        # EEG RECORDER
        # --------------------------------------------------------------

        self.eeg_recorder: LSLEEGRecorder | None = None

        # --------------------------------------------------------------
        # LSL TRIGGER
        # --------------------------------------------------------------

        self.lsl_trigger: (
            LSLStimulationTrigger | None
        ) = None

        lsl_config = (
            config.get(
                "stimulation",
                {},
            ).get(
                "lsl",
                {},
            )
        )

        if (
            not self.test_mode
            and lsl_config.get(
                "enabled",
                True,
            )
        ):

            self.lsl_trigger = (
                LSLStimulationTrigger(
                    stream_name=lsl_config.get(
                        "outlet_stream_name"
                    )
                )
            )

            self.lsl_trigger.connect()

            self.lsl_trigger.start_listening()

        # --------------------------------------------------------------
        # PSYCHOPY WINDOW
        # --------------------------------------------------------------

        self.win = None

    # ==================================================================
    # SETUP
    # ==================================================================

    def _resolve_subject(self) -> None:
        """
        Ask for Subject, Run, and Session numbers.
        """

        # --------------------------------------------------------------
        # TEST MODE
        # --------------------------------------------------------------

        if self.test_mode:

            if self.cli_args.subject:

                self.subject_id = normalize_id(
                    self.cli_args.subject,
                    "sub-",
                )

            else:

                self.subject_id = "999"

            return

        # --------------------------------------------------------------
        # PSYCHOPY MODE
        # --------------------------------------------------------------

        if PSYCHOPY_AVAILABLE:

            info = {
                "Subject ID": "",
                "Session Number": "",
                "Run": [
                    "Beginning of visit",
                    "End of visit",
                ],
            }

            dlg = gui.DlgFromDict(
                info,
                title="Stop Signal Task",
                sortKeys=False,
            )

            if not dlg.OK:

                raise SystemExit(0)

            self.subject_id = normalize_id(
                info["Subject ID"],
                "sub-",
            )

            if not self.subject_id:

                raise ValueError(
                    "Subject ID cannot be empty."
                )

            self.cli_args.session = str(
                info["Session Number"]
            ).strip()

            if not self.cli_args.session:

                raise ValueError(
                    "Session Number cannot be empty."
                )

            self.visit_phase = (
                "pre-stim"
                if info["Run"] == "Beginning of visit"
                else "post-stim"
            )

        # --------------------------------------------------------------
        # NON-PSYCHOPY MODE
        # --------------------------------------------------------------

        else:

            if self.cli_args.subject:

                self.subject_id = normalize_id(
                    self.cli_args.subject,
                    "sub-",
                )

            else:

                self.subject_id = input(
                    "Subject ID: "
                )

    # ==================================================================
    # SESSION SETUP
    # ==================================================================

    def _configure_duration(self):
        if self.test_mode:
            return
        if self.cli_args.duration_minutes is not None:
            raise ValueError("--duration-minutes requires --test-mode")
        self.max_duration_seconds = SST_SECONDS[self.visit_phase]
        self.stop_rule = "duration"

    def _setup_session(self) -> None:
        """
        Set up session IDs, directories, and output file paths.

        The participant response directory is configurable through:

            paths.pre_stimulation_responses_dir

        in config.json.

        If it is missing, the script uses the requested Windows
        path as a fallback.
        """

        # --------------------------------------------------------------
        # SESSION NUMBER
        # --------------------------------------------------------------

        self.session_id = normalize_id(
            self.cli_args.session or "001",
            "ses-",
        )

        # --------------------------------------------------------------
        # DATE / TIME LABEL
        # --------------------------------------------------------------

        self.date_label = datetime.now().strftime(
            "%Y-%m-%d_%H-%M-%S"
        )

        # --------------------------------------------------------------
        # PATH CONFIGURATION
        # --------------------------------------------------------------

        paths_cfg = self.config.get(
            "paths",
            {},
        )

        # --------------------------------------------------------------
        # STANDARD DATA DIRECTORY
        # --------------------------------------------------------------

        data_root = Path(
            paths_cfg.get(
                "data_dir",
                "../data",
            )
        )

        self.data_dir = (
            Path(__file__).resolve().parent
            / data_root
        ).resolve() / (
            f"sub-{self.subject_id}"
        )

        self.data_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        # --------------------------------------------------------------
        # EEG DIRECTORY
        # --------------------------------------------------------------

        self.eeg_dir = (
            self.data_dir / "eeg"
        )

        self.eeg_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        # --------------------------------------------------------------
        # QC DIRECTORY
        # --------------------------------------------------------------

        self.qc_dir = (
            self.data_dir / "qc"
        )

        self.qc_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        # --------------------------------------------------------------
        # LOG DIRECTORY
        # --------------------------------------------------------------

        self.logs_dir = (
            self.data_dir / "logs"
        )

        self.logs_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        # --------------------------------------------------------------
        # PRE-STIMULATION RESPONSE DIRECTORY
        #
        # CONFIGURABLE THROUGH config.json
        #
        # FALLBACK PATH:
        # --------------------------------------------------------------

        default_pre_stim_dir = (
            r"C:\Users\Public\LAB PROJECTS\Smith-Lab"
            r"\tacs3-bluesky\stimulation"
            r"\pre-stimulation-participant-responses"
        )

        pre_stim_dir = paths_cfg.get(
            "pre_stimulation_responses_dir",
            default_pre_stim_dir,
        )

        if not pre_stim_dir:

            pre_stim_dir = (
                default_pre_stim_dir
            )

        self.pre_stimulation_responses_dir = (
            Path(pre_stim_dir)
        )

        self.pre_stimulation_responses_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        # --------------------------------------------------------------
        # RUN LABEL
        # --------------------------------------------------------------

        if self.cli_args.localizer:

            self.run_label = (
                "run-localizer"
            )

        else:

            # Keep the existing internal run label for compatibility.
            self.run_label = "run-01"

        # --------------------------------------------------------------
        # PARTICIPANT RESPONSE FILE
        #
        # IMPORTANT:
        # This uses task-SST.
        #
        # It does NOT use task-bandit.
        # --------------------------------------------------------------

        self.pre_stimulation_response_path = (
            self.pre_stimulation_responses_dir
            / (
                f"sub-{self.subject_id}-{self.session_id}"
                f"_task-SST_{self.visit_phase}"
                f"_{self.date_label}"
                f".csv"
            )
        )

        # --------------------------------------------------------------
        # MARKER LOG
        # --------------------------------------------------------------

        base = (
            f"sub-{self.subject_id}"
            f"_ses-{self.session_id}"
            f"_{self.run_label}"
            f"_task-SST"
        )

        self.marker_log_path = (
            self.logs_dir
            / f"{base}_markers.jsonl"
        )

        # --------------------------------------------------------------
        # EEG SUMMARY
        # --------------------------------------------------------------

        self.eeg_summary_path = (
            self.logs_dir
            / f"{base}_eeg_summary.json"
        )

        # --------------------------------------------------------------
        # OPERATOR OUTPUT
        # --------------------------------------------------------------

        print(
            "\n=================================================="
        )

        print(
            "SST OUTPUT CONFIGURATION"
        )

        print(
            "=================================================="
        )

        print(
            "Participant response directory:"
        )

        print(
            self.pre_stimulation_responses_dir
        )

        print(
            "\nParticipant response CSV:"
        )

        print(
            self.pre_stimulation_response_path
        )

        print(
            "\n=================================================="
        )

    # ==================================================================
    # STOP RULE
    # ==================================================================

    def _should_stop_run(self) -> bool:

        if self.run_start_time is None:

            return False

        elapsed = (
            time.time()
            - self.run_start_time
        )

        duration_reached = (
            elapsed
            >= self.max_duration_seconds
        )

        trial_target_reached = (
            self.target_trials is not None
            and self.current_trial
            >= self.target_trials
        )

        if self.stop_rule == "duration":

            return duration_reached

        if self.stop_rule == "trials":

            return trial_target_reached

        if self.stop_rule == "duration_and_trials":

            return (
                duration_reached
                and trial_target_reached
            )

        return (
            duration_reached
            or trial_target_reached
        )

    # ==================================================================
    # EEG RECORDING
    # ==================================================================

    def _start_eeg_recording_if_requested(
        self,
    ) -> None:

        eeg_config = self.config.get(
            "eeg_recording",
            {},
        )

        if not eeg_config.get(
            "record_lsl_eeg_during_localizer",
            True,
        ):

            return

        self.eeg_recorder = (
            LSLEEGRecorder(
                preferred_stream_type=eeg_config.get(
                    "preferred_stream_type",
                    "EEG",
                ),
                preferred_stream_name_contains=eeg_config.get(
                    "preferred_stream_name_contains",
                    "StarStim",
                ),
            )
        )

        if not self.eeg_recorder.start():

            print(
                "EEG recording not started: "
                f"{self.eeg_recorder.status_message}"
            )

    def _stop_eeg_recording(
        self,
    ) -> None:

        if (
            self.eeg_recording_saved
            or self.eeg_recorder is None
        ):

            return

        eeg_config = self.config.get(
            "eeg_recording",
            {},
        )

        basename = (
            f"sub-{self.subject_id}"
            f"_ses-{self.session_id}"
            f"_{self.run_label}"
            f"_task-SST_eeg"
        )

        summary = self.eeg_recorder.save(
            self.eeg_dir,
            basename,
            write_raw_csv=eeg_config.get(
                "write_raw_csv",
                True,
            ),
            write_raw_npz=eeg_config.get(
                "write_raw_npz",
                True,
            ),
            extra_metadata={
                "subject_id": (
                    f"sub-{self.subject_id}"
                ),
                "session_id": (
                    f"ses-{self.session_id}"
                ),
                "task": "SST",
                "run_label": self.run_label,
            },
        )

        save_recording_summary(
            summary,
            self.eeg_summary_path,
        )

        self.eeg_recording_saved = True

    # ==================================================================
    # MAIN ENTRY POINT
    # ==================================================================

    def run(self) -> None:

        try:

            self._resolve_subject()

            self._configure_duration()
            self._setup_session()

            if self.test_mode:

                self._run_test_mode()

            else:

                self._run_psychopy()
                self.finished_normally = (
                    not self.task_should_stop and not self.auto_respond
                    and self.run_end_task_time is not None
                    and self.run_end_task_time >= self.max_duration_seconds
                )

        except KeyboardInterrupt:

            print(
                "\nSession interrupted by user"
            )

        finally:

            self.cleanup()

    # ==================================================================
    # CLEANUP
    # ==================================================================

    def cleanup(self) -> None:

        if (
            self.run_start_time is not None
            and self.run_end_lsl_time is None
        ):

            self.run_end_task_time = (
                time.time()
                - self.run_start_time
            )

            self.run_end_lsl_time = (
                self.event_logger.send(
                    200,
                    "run_end",
                    {
                        "task": "SST",
                        "run": self.run_label,
                    },
                )
            )

        self.save_events()

        if self.lsl_trigger:

            self.lsl_trigger.stop_listening()

        self._stop_eeg_recording()

        if (
            not self._marker_log_saved
            and self.event_logger.events
        ):

            self.event_logger.save(
                self.marker_log_path
            )

            self._marker_log_saved = True

    # ==================================================================
    # TEST MODE
    # ==================================================================

    def _run_test_mode(self) -> None:

        rng = np.random.default_rng(
            911
        )

        self.ssd = (
            self.initial_ssd_sec
        )

        self.run_start_time = (
            time.time()
        )

        self.run_start_task_time = 0.0

        self.run_start_lsl_time = (
            self.event_logger.send(
                100,
                "run_start",
                {
                    "task": "SST",
                    "run": self.run_label,
                },
            )
        )

        while not self._should_stop_run():

            trial_num = (
                self.current_trial + 1
            )

            direction = (
                "left"
                if trial_num % 2
                else "right"
            )

            is_stop = bool(
                rng.random()
                < self.stop_probability
            )

            rt = float(
                rng.normal(
                    0.42,
                    0.07,
                )
            )

            rt = max(
                0.05,
                rt,
            )

            responded = (
                not is_stop
                or rng.random() < 0.5
            )

            response_key = ""

            if responded:

                expected_key = (
                    "1"
                    if direction == "left"
                    else "0"
                )

                response_key = (
                    expected_key
                    if rng.random() < 0.95
                    else (
                        "0"
                        if expected_key == "1"
                        else "1"
                    )
                )

            stim_onset_unix_time = time.time() * 1000.0
            response_onset_unix_time = (
                stim_onset_unix_time + rt * 1000.0
                if responded
                else None
            )
            stop_onset_unix_time = (
                stim_onset_unix_time + self.ssd * 1000.0
                if is_stop
                else None
            )

            self._record_trial(
                trial_num,
                direction,
                is_stop,
                responded,
                rt if responded else None,
                self.ssd,
                stim_onset_unix_time=stim_onset_unix_time,
                stop_onset_unix_time=stop_onset_unix_time,
                response_onset_unix_time=response_onset_unix_time,
                response_key=response_key,
            )

            if is_stop:

                self.ssd = (

                    min(
                        self.max_ssd_sec,
                        self.ssd
                        + self.ssd_step_sec,
                    )

                    if not responded

                    else max(
                        self.min_ssd_sec,
                        self.ssd
                        - self.ssd_step_sec,
                    )
                )

            self.current_trial += 1

        self.run_end_task_time = (
            time.time()
            - self.run_start_time
        )

        self.run_end_lsl_time = (
            self.event_logger.send(
                200,
                "run_end",
                {
                    "task": "SST",
                    "run": self.run_label,
                },
            )
        )

        print(
            "SST test mode complete: "
            f"{self.current_trial} "
            "simulated trials."
        )

    # ==================================================================
    # WAITING / INSTRUCTION SCREEN
    # ==================================================================

    def _show_waiting_screen(
        self,
        msg_stim,
        start_screen: bool = False,
    ) -> bool:

        msg_stim.draw()

        self.win.flip()

        if self.auto_respond:

            core.wait(0.05)

            return True

        # --------------------------------------------------------------
        # LSL LISTENING
        # --------------------------------------------------------------

        listen_lsl = (
            not self.cli_args.localizer
            and self.lsl_trigger is not None
        )

        while True:

            keys = event.getKeys(
                keyList=[
                    "space",
                    "equal",
                    "escape",
                    "z",
                ]
            )

            # ----------------------------------------------------------
            # SPACE
            # ----------------------------------------------------------

            if start_screen:
                if "equal" in keys:
                    return True
            elif (
                "space" in keys
                or "equal" in keys
            ):

                return True

            # ----------------------------------------------------------
            # ESCAPE / Z
            # ----------------------------------------------------------

            if (
                "escape" in keys
                or "z" in keys
            ):

                return False

            # ----------------------------------------------------------
            # LSL START TRIGGER
            # ----------------------------------------------------------

            if listen_lsl:

                try:

                    marker_code, _ = (
                        self.lsl_trigger
                        .marker_queue
                        .get_nowait()
                    )

                    if (
                        marker_code
                        == self.lsl_trigger.TASK_START_MARKER
                    ):

                        print(
                            "LSL: marker "
                            f"{marker_code} received. "
                            "Starting task."
                        )

                        return True

                except queue.Empty:

                    pass

            core.wait(0.01)

    # ==================================================================
    # PSYCHOPY
    # ==================================================================

    def _run_psychopy(self) -> None:

        if not PSYCHOPY_AVAILABLE:

            raise RuntimeError(
                "PsychoPy is not installed. "
                "Use --test-mode or install "
                "psychopy to run SST."
            )

        script_dir = (
            Path(__file__).resolve().parent
            / "sst"
        )

        screen = int(
            self.cli_args.screen
            if self.cli_args.screen is not None
            else 0
        )

        self.win = visual.Window(
            size=(1200, 900),
            color="grey",
            fullscr=(
                not self.cli_args.windowed
            ),
            units="pix",
            screen=screen,
            allowGUI=False,
        )

        win = self.win

        try:

            # ==========================================================
            # IMAGE STIMULI
            # ==========================================================

            image_stimuli = {

                "left": visual.ImageStim(
                    win,
                    image=str(
                        script_dir
                        / "images"
                        / "left_arrow.png"
                    ),
                    size=(518, 300),
                ),

                "right": visual.ImageStim(
                    win,
                    image=str(
                        script_dir
                        / "images"
                        / "right_arrow.png"
                    ),
                    size=(518, 300),
                ),

                "left_red": visual.ImageStim(
                    win,
                    image=str(
                        script_dir
                        / "images"
                        / "left_red_arrow.png"
                    ),
                    size=(518, 300),
                ),

                "right_red": visual.ImageStim(
                    win,
                    image=str(
                        script_dir
                        / "images"
                        / "right_red_arrow.png"
                    ),
                    size=(518, 300),
                ),
            }

            # ==========================================================
            # FIXATION
            # ==========================================================

            fixation = visual.TextStim(
                win,
                text="+",
                height=40,
            )

            # ==========================================================
            # ==========================================================
            # INSTRUCTION SCREENS
            # ==========================================================

            instruction_pages = [
                (
                    "Stop Signal Task\n\n"
                    "Welcome to the Stop-Signal Task!\n\n"
                    "Press SPACE to continue."
                ),
                (
                    "Your task is to respond to the black arrows "
                    "that appear on the screen.\n\n"
                    "When you see a LEFT ARROW, press 1.\n\n"
                    "When you see a RIGHT ARROW, press 0.\n\n"
                    "Press SPACE to continue."
                ),
                (
                    "On some trials, a RED ARROW will appear shortly "
                    "after the black arrow.\n\n"
                    "When this happens, you should refrain from responding.\n\n"
                    "Press SPACE to continue."
                ),
                (
                    "On some trials where you see a RED ARROW, it will "
                    "appear very quickly.\n\n"
                    "On other trials, it will take longer to appear, "
                    "and it will be difficult to refrain from responding.\n\n"
                    "Press SPACE to continue."
                ),
                BLINK_PAGE,
                (
                    "Try to respond as soon as you see the black arrow.\n\n"
                    "Please wait for the experimenter to start the task, then\n\n"
                    "Press = to begin."
                ),
            ]

            for page_index, page_text in enumerate(instruction_pages):

                instruction_stim = visual.TextStim(
                    win,
                    text=page_text,
                    color="white",
                    height=36,
                    wrapWidth=900,
                    alignText="center",
                )

                if not self._show_waiting_screen(
                    instruction_stim,
                    start_screen=(page_index == len(instruction_pages) - 1),
                ):
                    return

            # ==========================================================
            # START EEG RECORDING
            # ==========================================================

            self._start_eeg_recording_if_requested()

            # ==========================================================
            # START RUN CLOCK
            # ==========================================================

            self.run_start_time = (
                time.time()
            )

            self.run_start_task_time = 0.0

            self.run_start_lsl_time = (
                self.event_logger.send(
                    100,
                    "run_start",
                    {
                        "task": "SST",
                        "run": self.run_label,
                    },
                )
            )

            self.ssd = (
                self.initial_ssd_sec
            )

            global_clock = core.Clock()

            # ==========================================================
            # MAIN TRIAL LOOP
            # ==========================================================

            while (
                not self._should_stop_run()
                and not self.task_should_stop
            ):

                trial_num = (
                    self.current_trial + 1
                )

                direction = random.choice(
                    [
                        "left",
                        "right",
                    ]
                )

                is_stop = (
                    random.random()
                    < self.stop_probability
                )

                expected_key = (
                    "1"
                    if direction == "left"
                    else "0"
                )

                isi = random.uniform(
                    *self.isi_range_sec
                )

                iti = random.uniform(
                    *self.iti_range_sec
                )

                # ------------------------------------------------------
                # FIXATION / ISI
                # ------------------------------------------------------

                fixation.draw()

                win.flip()

                core.wait(isi)
                if self._should_stop_run():
                    break

                # ------------------------------------------------------
                # GO STIMULUS
                # ------------------------------------------------------

                image_stimuli[
                    direction
                ].draw()

                win.flip()

                # Capture Unix timestamp at the actual GO stimulus onset,
                # matching the Bandit pre-stim timing convention.
                stim_onset_unix_time = time.time() * 1000.0

                stim_onset = (
                    global_clock.getTime()
                )

                stim_lsl = (
                    self.event_logger.send(
                        int(
                            self.marker_codes.get(
                                "sst_go",
                                110,
                            )
                        ),
                        "sst_go",
                        {
                            "trial_num": trial_num,
                            "stimulus": direction,
                            "stim_onset_unix_time": stim_onset_unix_time,
                        },
                    )
                )

                trial_clock = core.Clock()

                responded = False

                response_key = ""

                response_time = None
                response_onset_unix_time = None

                stop_presented = False
                stop_onset_unix_time = None

                stop_lsl_time = None

                simulated_rt = (
                    max(
                        0.05,
                        random.gauss(
                            0.42,
                            0.07,
                        ),
                    )
                    if self.auto_respond
                    else None
                )

                # ------------------------------------------------------
                # RESPONSE WINDOW
                # ------------------------------------------------------

                while (
                    trial_clock.getTime()
                    < self.stimulus_duration_sec
                ):

                    # --------------------------------------------------
                    # AUTO RESPONSE
                    # --------------------------------------------------

                    if self.auto_respond:

                        if (
                            not responded
                            and simulated_rt is not None
                            and trial_clock.getTime()
                            >= simulated_rt
                        ):

                            responded = True

                            response_key = (
                                expected_key
                                if random.random()
                                < 0.95
                                else (
                                    "0"
                                    if expected_key == "1"
                                    else "1"
                                )
                            )

                            response_time = (
                                simulated_rt
                            )
                            response_onset_unix_time = (
                                stim_onset_unix_time
                                + simulated_rt * 1000.0
                            )

                    # --------------------------------------------------
                    # REAL RESPONSE
                    # --------------------------------------------------

                    else:

                        keys = event.getKeys(
                            keyList=[
                                "1",
                                "0",
                                "z",
                            ],
                            timeStamped=trial_clock,
                        )

                        if keys:

                            for key, timestamp in keys:

                                if key == "z":

                                    self.task_should_stop = True

                                    break

                                responded = True

                                response_key = key

                                response_time = (
                                    float(timestamp)
                                )
                                response_onset_unix_time = (
                                    time.time() * 1000.0
                                )

                                break

                    # --------------------------------------------------
                    # RESPONSE RECEIVED
                    # --------------------------------------------------

                    if (
                        self.task_should_stop
                        or responded
                    ):

                        break

                    # --------------------------------------------------
                    # STOP SIGNAL
                    # --------------------------------------------------

                    if (
                        is_stop
                        and not stop_presented
                        and trial_clock.getTime()
                        >= self.ssd
                    ):

                        image_stimuli[
                            f"{direction}_red"
                        ].draw()

                        win.flip()

                        # Capture Unix timestamp at the actual STOP stimulus
                        # onset, in milliseconds since the Unix epoch.
                        stop_onset_unix_time = (
                            time.time() * 1000.0
                        )

                        stop_lsl_time = (
                            self.event_logger.send(
                                int(
                                    self.marker_codes.get(
                                        "sst_stop",
                                        111,
                                    )
                                ),
                                "sst_stop",
                                {
                                    "trial_num": trial_num,
                                    "ssd": self.ssd,
                                    "stop_onset_unix_time": stop_onset_unix_time,
                                },
                            )
                        )

                        stop_presented = True

                    if self.auto_respond:

                        core.wait(0.01)

                # ------------------------------------------------------
                # STOP TASK
                # ------------------------------------------------------

                if self.task_should_stop:

                    break

                # ------------------------------------------------------
                # RECORD TRIAL
                # ------------------------------------------------------

                self._record_trial(
                    trial_num,
                    direction,
                    is_stop,
                    responded,
                    response_time,
                    self.ssd,
                    stim_onset_task_time=stim_onset,
                    stim_onset_lsl_time=stim_lsl,
                    stim_onset_unix_time=stim_onset_unix_time,
                    stop_presented=stop_presented,
                    stop_onset_lsl_time=stop_lsl_time,
                    stop_onset_unix_time=stop_onset_unix_time,
                    response_onset_unix_time=response_onset_unix_time,
                    response_key=response_key,
                )

                # ------------------------------------------------------
                # UPDATE SSD
                # ------------------------------------------------------

                if is_stop:

                    self.ssd = (

                        min(
                            self.max_ssd_sec,
                            self.ssd
                            + self.ssd_step_sec,
                        )

                        if not responded

                        else max(
                            self.min_ssd_sec,
                            self.ssd
                            - self.ssd_step_sec,
                        )
                    )

                self.current_trial += 1

                # ------------------------------------------------------
                # ITI
                # ------------------------------------------------------

                fixation.draw()

                win.flip()

                core.wait(iti)

            # ==========================================================
            # END RUN
            # ==========================================================

            self.run_end_task_time = (
                time.time()
                - self.run_start_time
            )

            self.run_end_lsl_time = (
                self.event_logger.send(
                    200,
                    "run_end",
                    {
                        "task": "SST",
                        "run": self.run_label,
                    },
                )
            )

            print(
                "\nRun complete. "
                f"Total trials: "
                f"{self.current_trial}"
            )

            # ==========================================================
            # LOCALIZER FOLLOW-UP
            # ==========================================================

            if self.visit_phase == "pre-stim":
                print("After NIC export follow docs/sst_checkpoints.md for offline review.")

            # END SCREEN
            # ==========================================================

            end_msg = visual.TextStim(
                win,
                text=(
                    "Run complete.\n\n"
                    "Thank you!"
                ),
                color="white",
                height=36,
            )

            end_msg.draw()

            win.flip()

            if self.auto_respond:

                core.wait(0.05)

            else:

                event.waitKeys(
                    keyList=[
                        "space",
                        "escape",
                    ],
                    maxWait=8.0,
                )

        finally:

            if self.win is not None:

                self.win.close()

                self.win = None

    # ==================================================================
    # RECORD TRIAL
    # ==================================================================

    def _record_trial(
        self,
        trial_num: int,
        direction: str,
        is_stop: bool,
        responded: bool,
        rt: float | None,
        ssd: float,
        *,
        stim_onset_task_time: float | None = None,
        stim_onset_lsl_time: float | None = None,
        stim_onset_unix_time: float | None = None,
        stop_presented: bool | None = None,
        stop_onset_lsl_time: float | None = None,
        stop_onset_unix_time: float | None = None,
        response_onset_unix_time: float | None = None,
        response_key: str = "",
    ) -> None:

        # --------------------------------------------------------------
        # STOP PRESENTED
        # --------------------------------------------------------------

        stop_presented = (
            is_stop
            if stop_presented is None
            else stop_presented
        )

        m = self.marker_codes

        expected_key = (
            "1"
            if direction == "left"
            else "0"
        )

        # --------------------------------------------------------------
        # CURRENT TASK TIME
        # --------------------------------------------------------------

        if self.run_start_time is not None:

            now_task = (
                time.time()
                - self.run_start_time
            )

        else:

            now_task = 0.0

        stim_onset_task_time = (
            now_task
            if stim_onset_task_time is None
            else stim_onset_task_time
        )

        if stim_onset_unix_time is None and self.run_start_time is not None:
            stim_onset_unix_time = (
                self.run_start_time
                + stim_onset_task_time
            ) * 1000.0

        # --------------------------------------------------------------
        # GO MARKER
        # --------------------------------------------------------------

        if stim_onset_lsl_time is None:

            stim_onset_lsl_time = (
                self.event_logger.send(
                    int(
                        m.get(
                            "sst_go",
                            110,
                        )
                    ),
                    "sst_go",
                    {
                        "trial_num": trial_num,
                        "stimulus": direction,
                    },
                )
            )

        # --------------------------------------------------------------
        # STOP ONSET
        # --------------------------------------------------------------

        stop_onset_task_time = (
            stim_onset_task_time + ssd
            if stop_presented
            else None
        )

        if (
            stop_onset_unix_time is None
            and stop_presented
            and stim_onset_unix_time is not None
        ):
            stop_onset_unix_time = (
                stim_onset_unix_time
                + ssd * 1000.0
            )

        if stop_presented:

            if stop_onset_lsl_time is None:

                stop_onset_lsl_time = (
                    self.event_logger.send(
                        int(
                            m.get(
                                "sst_stop",
                                111,
                            )
                        ),
                        "sst_stop",
                        {
                            "trial_num": trial_num,
                            "ssd": ssd,
                        },
                    )
                )

        # --------------------------------------------------------------
        # RESPONSE
        # --------------------------------------------------------------

        response_onset_task_time = (
            stim_onset_task_time + rt
            if responded
            and rt is not None
            else None
        )

        if (
            response_onset_unix_time is None
            and responded
            and rt is not None
            and stim_onset_unix_time is not None
        ):
            response_onset_unix_time = (
                stim_onset_unix_time
                + rt * 1000.0
            )

        response_onset_lsl_time = None

        if (
            responded
            and rt is not None
        ):

            response_onset_lsl_time = (
                self.event_logger.send(
                    int(
                        m.get(
                            "sst_response",
                            120,
                        )
                    ),
                    "sst_response",
                    {
                        "trial_num": trial_num,
                        "rt": rt,
                        "response_onset_unix_time": response_onset_unix_time,
                    },
                )
            )

        # --------------------------------------------------------------
        # GO OUTCOMES
        # --------------------------------------------------------------

        go_correct = int(
            (not is_stop)
            and responded
            and (
                response_key
                in {
                    "",
                    expected_key,
                }
            )
        )

        go_incorrect = int(
            (not is_stop)
            and responded
            and response_key
            not in {
                "",
                expected_key,
            }
        )

        go_miss = int(
            (not is_stop)
            and not responded
        )

        # --------------------------------------------------------------
        # STOP OUTCOMES
        # --------------------------------------------------------------

        stop_success = int(
            is_stop
            and not responded
        )

        stop_failure = int(
            is_stop
            and responded
        )

        # --------------------------------------------------------------
        # OUTCOME MARKER
        # --------------------------------------------------------------

        if stop_success:

            outcome_marker = int(
                m.get(
                    "sst_stop_success",
                    131,
                )
            )

            outcome = (
                "stop_success"
            )

        elif stop_failure:

            outcome_marker = int(
                m.get(
                    "sst_stop_failure",
                    132,
                )
            )

            outcome = (
                "stop_failure"
            )

        elif go_correct:

            outcome_marker = int(
                m.get(
                    "sst_go_correct",
                    133,
                )
            )

            outcome = (
                "go_correct"
            )

        elif go_incorrect:

            outcome_marker = int(
                m.get(
                    "sst_go_incorrect",
                    134,
                )
            )

            outcome = (
                "go_incorrect"
            )

        else:

            outcome_marker = int(
                m.get(
                    "sst_go_miss",
                    135,
                )
            )

            outcome = (
                "go_miss"
            )

        # --------------------------------------------------------------
        # SEND OUTCOME MARKER
        # --------------------------------------------------------------

        outcome_lsl_time = (
            self.event_logger.send(
                outcome_marker,
                outcome,
                {
                    "trial_num": trial_num,
                },
            )
        )

        # --------------------------------------------------------------
        # SAVE TRIAL
        # --------------------------------------------------------------

        self.results.append(
            {
                "subject_id": (
                    f"sub-{self.subject_id}"
                ),

                "session_id": (
                    f"ses-{self.session_id}"
                ),

                "run": (
                    self.run_label
                ),

                "localizer": int(
                    bool(
                        self.cli_args.localizer
                    )
                ),

                "trialNumber": (
                    trial_num
                ),

                "stim_onset": (
                    stim_onset_task_time
                ),

                "stim_onset_lsl_time": (
                    stim_onset_lsl_time
                ),

                "stim_onset_unix_time": (
                    stim_onset_unix_time
                ),

                "stop_onset": (
                    stop_onset_task_time
                    if stop_onset_task_time
                    is not None
                    else ""
                ),

                "stop_onset_lsl_time": (
                    stop_onset_lsl_time
                    if stop_onset_lsl_time
                    is not None
                    else ""
                ),

                "stop_onset_unix_time": (
                    stop_onset_unix_time
                    if stop_onset_unix_time
                    is not None
                    else ""
                ),

                "response_onset": (
                    response_onset_task_time
                    if response_onset_task_time
                    is not None
                    else ""
                ),

                "response_onset_lsl_time": (
                    response_onset_lsl_time
                    if response_onset_lsl_time
                    is not None
                    else ""
                ),

                "response_onset_unix_time": (
                    response_onset_unix_time
                    if response_onset_unix_time
                    is not None
                    else ""
                ),

                "outcome_lsl_time": (
                    outcome_lsl_time
                ),

                "marker_code": (
                    outcome_marker
                ),

                "stimulus": (
                    direction
                ),

                "stop": int(
                    is_stop
                ),

                "response": bool(
                    responded
                ),

                "response_key": (
                    response_key
                ),

                "rt": (
                    rt
                    if rt is not None
                    else ""
                ),

                "ssd": round(
                    float(ssd),
                    3,
                ),

                "go_correct": (
                    go_correct
                ),

                "go_incorrect": (
                    go_incorrect
                ),

                "go_miss": (
                    go_miss
                ),

                "stop_success": (
                    stop_success
                ),

                "stop_failure_arrowcorrect": (
                    bool(
                        response_key
                        in {
                            "",
                            expected_key,
                        }
                    )
                    if stop_failure
                    else ""
                ),

                "outcome": (
                    outcome
                ),

                "run_start_lsl_time": (
                    self.run_start_lsl_time
                ),

                "run_end_lsl_time": (
                    self.run_end_lsl_time
                ),

                "run_start_task_time": (
                    0.0
                ),

                "run_end_task_time": (
                    self.run_end_task_time
                ),
            }
        )

    # ==================================================================
    # SAVE EVENTS
    # ==================================================================

    def save_events(self) -> None:
        """
        Save participant response data.

        CSV files are saved directly into the configured
        pre-stimulation participant response directory.

        Filename:

            sub-{subject}_ses-{session}_{run}_task-SST_{date-time}.csv
        """

        if self._saved:

            return

        if not self.results:

            print(
                "No participant response trials "
                "were recorded. No CSV was written."
            )

            return

        if (
            self.pre_stimulation_responses_dir
            is None
        ):

            raise RuntimeError(
                "Pre-stimulation response directory "
                "has not been configured."
            )

        # --------------------------------------------------------------
        # UPDATE RUN END TIMES
        # --------------------------------------------------------------

        for row in self.results:
            elapsed = (row["stim_onset_unix_time"] - self.run_start_time * 1000) / 1000
            row.update(
                sst_run_token=self.sst_run_token, sst_phase=self.visit_phase,
                sst_planned_seconds=self.max_duration_seconds,
                sst_complete=int(self.finished_normally),
                run_start_unix_time=self.run_start_time * 1000,
                sst_segment=("matched" if 0 <= elapsed < 300 else
                             "calibration" if self.visit_phase == "pre-stim"
                             and 300 <= elapsed < 450 else "outside"),
            )

            row[
                "run_end_lsl_time"
            ] = self.run_end_lsl_time

            row[
                "run_end_task_time"
            ] = self.run_end_task_time

        # --------------------------------------------------------------
        # BASE FILE PATH
        #
        # IMPORTANT:
        # task-SST, NOT task-bandit.
        # --------------------------------------------------------------

        base = (
            self.pre_stimulation_responses_dir
            / (
                f"sub-{self.subject_id}-{self.session_id}"
                f"_task-SST_{self.visit_phase}"
                f"_{self.date_label}"
            )
        )

        fields = list(
            self.results[0].keys()
        )

        # --------------------------------------------------------------
        # CSV
        # --------------------------------------------------------------

        csv_path = (
            base.with_suffix(".csv")
        )

        with csv_path.open(
            "w",
            encoding="utf-8",
            newline="",
        ) as handle:

            writer = csv.DictWriter(
                handle,
                fieldnames=fields,
                delimiter=",",
            )

            writer.writeheader()

            writer.writerows(
                self.results
            )

        self._saved = True

        # --------------------------------------------------------------
        # CONFIRM OUTPUT
        # --------------------------------------------------------------

        print(
            "\n=================================================="
        )

        print(
            "SST PARTICIPANT RESPONSE DATA SAVED"
        )

        print(
            "=================================================="
        )

        print(
            f"CSV:\n{csv_path}"
        )

        print(
            f"\nTrials saved: {len(self.results)}"
        )

        print(
            "=================================================="
        )


# ======================================================================
# ARGUMENT PARSER
# ======================================================================

def build_arg_parser() -> argparse.ArgumentParser:

    parser = argparse.ArgumentParser(
        description=(
            "Run the Stop Signal Task "
            "with optional NIC-2 LSL trigger sync."
        )
    )

    # --------------------------------------------------------------
    # CONFIG
    # --------------------------------------------------------------

    parser.add_argument(
        "--config",
        default=str(
            Path(__file__).resolve().parent
            / "config.json"
        ),
    )

    # --------------------------------------------------------------
    # SUBJECT
    # --------------------------------------------------------------

    parser.add_argument(
        "--subject",
        help=(
            "Subject ID, with or without "
            "the sub- prefix."
        ),
    )

    # --------------------------------------------------------------
    # SESSION
    # --------------------------------------------------------------

    parser.add_argument(
        "--session",
        default="001",
        help=(
            "Session ID, with or without "
            "the ses- prefix."
        ),
    )

    # --------------------------------------------------------------
    # LOCALIZER
    # --------------------------------------------------------------

    parser.add_argument(
        "--localizer",
        action="store_true",
        help=(
            "Mark this as the pre-stimulation "
            "baseline run. Labels the file "
            "run-localizer and skips the "
            "LSL start trigger."
        ),
    )

    # --------------------------------------------------------------
    # DURATION
    # --------------------------------------------------------------

    parser.add_argument(
        "--duration-minutes",
        type=float,
        help=(
            "Test mode only. Override the configured "
            "run duration."
        ),
    )

    # --------------------------------------------------------------
    # TEST MODE
    # --------------------------------------------------------------

    parser.add_argument(
        "--test-mode",
        action="store_true",
        help=(
            "Run without PsychoPy, LSL, "
            "or stimulation hardware."
        ),
    )

    # --------------------------------------------------------------
    # AUTO RESPONSE
    # --------------------------------------------------------------

    parser.add_argument(
        "--auto-respond",
        action="store_true",
        help=(
            "Auto-start and simulate "
            "button responses."
        ),
    )

    # --------------------------------------------------------------
    # SCREEN
    # --------------------------------------------------------------

    parser.add_argument(
        "--screen",
        type=int,
        help=(
            "Monitor index for the "
            "PsychoPy window."
        ),
    )

    # --------------------------------------------------------------
    # WINDOWED
    # --------------------------------------------------------------

    parser.add_argument(
        "--windowed",
        action="store_true",
        help=(
            "Run in a window instead "
            "of fullscreen."
        ),
    )

    return parser


# ======================================================================
# MAIN
# ======================================================================

def main() -> int:

    cli_args = (
        build_arg_parser()
        .parse_args()
    )

    config = load_config(
        cli_args.config
    )

    task = SSTTask(
        config,
        cli_args,
    )

    task.run()

    return 0


# ======================================================================
# SCRIPT ENTRY
# ======================================================================

if __name__ == "__main__":

    raise SystemExit(
        main()
    )