import pickle 
import os.path as ospath
import utils
import time

DATA_PATH = "ECG/cpsc_2018"
PICKLE_PATH = "data.pkl"

start_time = time.time()
df = utils.load_df(DATA_PATH)
print(f"Data loaded from {DATA_PATH} in {time.time()-start_time:.2f} seconds")

start_time = time.time()
with open(PICKLE_PATH, 'wb') as f:
    pickle.dump(df, f)
print(f"Data saved to {PICKLE_PATH} in {time.time()-start_time:.2f} seconds")


