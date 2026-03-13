import numpy as np
import pandas as pd
import os 
import os.path as ospath
import scipy
import neurokit2 as nk
import scipy.stats as stats

LABELS = pd.read_csv(r"https://raw.githubusercontent.com/physionetchallenges/physionetchallenges.github.io/master/2020/Dx_map.csv")

def translate_diagnostic(diagnostic_code):
    """
    This function returns the diagnostic label for a given diagnostic code.
    """

    label = "Other"

    if not diagnostic_code.isdigit():
        return label
    
    diagnostic_code=int(diagnostic_code)
    if diagnostic_code in LABELS['SNOMED CT Code'].values:
        label = LABELS.loc[LABELS['SNOMED CT Code'] == diagnostic_code,'Dx'].values[0]
    return label

def load_data(id, folder_path = "./ECG"):
    """
    This function loads the data for a given patient id.
    """
    data = dict()
    data["id"] = id
    for file in os.listdir(folder_path):
        if file.startswith(id):
            if file.endswith("hea"):
                data["sex"] = get_sex(ospath.join(folder_path, file))
                data["age"] = get_age(ospath.join(folder_path, file))
                data["diagnostic"] = get_diagnostic(ospath.join(folder_path, file))
            elif file.endswith("mat"):
                data["signal"] = scipy.io.loadmat(ospath.join(folder_path, file)) ["val"][0]
    return data

def get_sex(file_path):
    
    with open(file_path, 'r') as file:
        for line in file:
            if line.startswith("# Sex"):
                return line.split(":")[1].strip()
    return None

def load_df(folder_path = "./ECG"):
    """
    This function loads the data for all patients in the given folder. Default folder is "./ECG".
    """
    if not ospath.exists(folder_path):
        raise FileNotFoundError(f"Data folder {folder_path} does not exist.")
    
    rows = []
    for root, dirs, files in os.walk(folder_path):
        if root.split("/")[-1].startswith("g") and root.split("/")[-1][1:].isdigit(): # if it's of the form gXXX
            new_rows = load_gfolder(root)
            rows.extend(new_rows)
    return pd.DataFrame(rows)


def load_gfolder(gfolder_path):
    """
    This function loads the data for all patients in the given folder.
    """
    if not ospath.exists(gfolder_path):
        raise FileNotFoundError(f"Data folder {gfolder_path} does not exist.")
    
    rows=[]
    record_path = ospath.join(gfolder_path, "RECORDS")

    if not ospath.exists(record_path):
        gfolder_name = gfolder_path.split("/")[-1]
        raise FileNotFoundError(f"Data folder {gfolder_name} does not contain a RECORDS file.")
    
    ids = []
    with open(record_path, 'r') as record_file:
        for line in record_file:
            ids.append(line.strip())
    for id in ids:
        rows.append(load_data(id, gfolder_path))
    return rows




def get_age(file_path):

    with open(file_path, 'r') as file:
        for line in file:
            if line.startswith("# Age"):
                age = line.split(":")[1].strip()
                if age.isdigit():
                    return int(age)
                else: 
                    return np.nan
    return None

def get_diagnostic(file_path):
    
    with open(file_path, 'r') as file:
        for line in file:
            if line.startswith("# Dx"):
                return translate_diagnostic(line.split(":")[1].strip())
    return None


def calculate_entropy(signal):
    """
    Calculate the entropy of a signal.

    Parameters:
    signal (array-like): The input signal.

    Returns:
    float: The entropy of the signal.
    """
    # Normalize the signal to get a probability distribution
    signal_prob = np.histogram(signal, bins=256, density=True)[0]
    signal_prob = signal_prob[signal_prob > 0]  # Remove zero probabilities to avoid log(0)
    
    # Calculate entropy
    entropy = stats.entropy(signal_prob)
    
    return entropy

def clean_and_extract(ecg_signal, sampling_rate=500):
    
    analysis = nk.ecg_process(ecg_signal, sampling_rate=500)
    (result_df, additional_dict) = analysis
    heart_rate_variability = np.std(result_df["ECG_Rate"])
    heart_rate_mean = np.mean(result_df["ECG_Rate"])
    heart_rate_max= np.max(result_df["ECG_Rate"])
    heart_rate_min= np.min(result_df["ECG_Rate"])
    
    ECG_clean = result_df["ECG_Clean"]
    entropy = calculate_entropy(ecg_signal)
    high_freq_power = calculate_high_freq_power(ecg_signal, sampling_rate=500)

    return dict(heart_rate_variability=heart_rate_variability, heart_rate_mean=heart_rate_mean, heart_rate_max=heart_rate_max, heart_rate_min=heart_rate_min, entropy=entropy, high_freq_power= high_freq_power, ECG_clean=ECG_clean)

def calculate_high_freq_power(ecg_signal, sampling_rate=500, high_freq_threshold=40):
    
    dtft = np.fft.fft(ecg_signal)
    freqs = np.fft.fftfreq(len(ecg_signal), d=1/sampling_rate)

    # Integrate the DTFT over the high frequencies (e.g., above 40 Hz)
    high_freq_indices = np.where(freqs > high_freq_threshold)
    high_freq_power = np.sum(np.abs(dtft[high_freq_indices])**2)

    return high_freq_power
