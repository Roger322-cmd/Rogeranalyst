import datetime
import numpy as np
import pandas as pd

import datetime
import numpy as np
import pandas as pd

def make_json_safe(obj):
    if isinstance(obj, (datetime.datetime, datetime.date, datetime.time, pd.Timestamp, np.datetime64)):
        return str(obj)
    if isinstance(obj, (np.integer, np.int64, np.int32)):
        return int(obj)
    if isinstance(obj, (np.floating, np.float64, np.float32)):
        return float(obj)
    if isinstance(obj, list):
        return [make_json_safe(i) for i in obj]
    if isinstance(obj, dict):
        return {str(k): make_json_safe(v) for k, v in obj.items()}
    if obj is pd.NA or (isinstance(obj, float) and np.isnan(obj)):
        return None
    return obj

#def make_json_safe(obj):
    """Recursively convert all non-JSON-serializable objects to safe types."""

    # Convert datetime-like objects
    #if isinstance(obj, (datetime.datetime, datetime.date, datetime.time, pd.Timestamp, np.datetime64)):
      #  return str(obj)

    # Convert numpy numbers
  #  if isinstance(obj, (np.integer, np.int64, np.int32)):
       # return int(obj)
   # if isinstance(obj, (np.floating, np.float64, np.float32)):
       # return float(obj)

    # Convert lists
 #   if isinstance(obj, list):
        #return [make_json_safe(i) for i in obj]

    # Convert dicts
  #  if isinstance(obj, dict):
       # return {str(k): make_json_safe(v) for k, v in obj.items()}

    # Convert pandas NA
   # if obj is pd.NA:
      #  return None

    # Convert numpy NaN
  #  if isinstance(obj, float) and np.isnan(obj):
       # return None

    #return obj
