from pathlib import Path
from pyterrainmaker.dtm import prepare_dtm


prepare_dtm(input_path=Path("source"), intermediate_path=Path("intermediate"))