"""Local, read-only inputs to the final blinded review."""
from pathlib import Path
import sys
import json
import numpy as np
import pandas as pd
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'followup'))
from base import ROOT, OUT, VISIT, RUN, load, sha, verify, read as prev, PRIVATE as FOLLOW
PRIVATE = ROOT/'audit_private/final_review'
PRIVATE.mkdir(parents=True, exist_ok=True, mode=0o700)
SEED = 120326

def save(frame, name, public=False):
    if public:
        banned = {'participant','source_file','collection_date','session','recording','date','study_id'}
        if banned.intersection(frame.columns):
            raise ValueError('Only aggregate data may be exported')
    frame.to_csv((HERE if public else PRIVATE)/name, index=False, float_format='%.9g')
