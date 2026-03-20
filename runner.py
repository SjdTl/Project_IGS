"""
Runs at least on Windows.
There might be some issues with a race condition between opening the .raw files for reading 
and LTSpice writing these files.
It works on my machine
"""


import os 
import shutil
import re
import io
import sys
import time

from PyLTSpice import SimRunner, SpiceEditor, RawRead

from matplotlib.ticker import EngFormatter
import matplotlib.pyplot as plt
import scienceplots
plt.style.use(['science','ieee', 'no-latex'])

import pandas as pd
import numpy as np
from scipy.constants import Boltzmann as kB

dir_path = os.path.dirname(os.path.realpath(__file__))

def run_circuit(instruction, namepath, Cf, Cs, CL, Id, Wn, Ln, Wp, Lp):
    """
    Description
    -----------
    Run circuit in LTSpice with certain variables and instructions

    Parameters
    ----------
    instruction : str
        Specify running transient, noise or operating point simulation
    namepath : str 
        Full path to the circuit asc file, without the extension (.asc)
    Cf, Cs, CL, ... : float 
        Variables to pass to the circuit
    """
    LTC = SimRunner(output_folder=os.path.join(dir_path, "Code"))
    LTC.create_netlist(rf"{namepath}.asc")
    netlist = SpiceEditor(rf"{namepath}.net")
    if instruction == "tran":
        netlist.add_instructions("; Simulation settings",
                                ".tran 0 10n 0 0.005n",
                                ".options plotwinsize=0",)
    elif instruction == "noise":
        netlist.add_instructions(".noise V(Vo) Vin dec 100 10 10G")
    elif instruction == "op":
        netlist.add_instructions(rf".op")
    else:
        raise ValueError(rf"Instruction {instruction} not recognized")
    
    netlist.set_parameters(Cf=Cf, Cs=Cs, CL=CL, Id=Id, Wn=Wn, Ln=Ln, Wp=Wp, Lp=Lp)
    LTC.run(netlist, run_filename=rf"{namepath}_{instruction}")
    LTC.wait_completion(1)
    time.sleep(0.2)
    return LTC
        
def operating_point(namepath, Cf, Cs, CL, Id, Wn, Ln, Wp, Lp):
    """
    Description
    -----------
    Do an operating point simulation and export the .log data (the MOSFET Id, V_GT, C_DS, etc.) as csv

    Parameters
    ----------
    namepath : str 
        Full path to the circuit asc file, without the extension (.asc)
    Cf, Cs, CL, ... : float 
        Variables to pass to the circuit
    """
    LTC = run_circuit("op", namepath, Cf, Cs, CL, Id, Wn, Ln, Wp, Lp)

    # READING LOG FILE
    with open(rf"{namepath}_op.log", "r") as file:
        content = file.read()

    start_tag = "Semiconductor Device Operating Points:"
    end_tag = "Date: "
    try:
        data_section = content.split(start_tag, 1)[1]
    except IndexError:
        raise ValueError("Could not find the start of the operating points data.")
    data_section = data_section.split(end_tag, 1)[0]
    
    lines = data_section.split('\n')
    filtered_lines = [
        line for line in lines 
        if line.strip() and not line.strip().startswith('---')
    ]
    cleaned_data = '\n'.join(
        re.sub(r'\s{2,}', ' ', line.strip()) for line in filtered_lines
    )
    split_data = cleaned_data.split("Name:")
    dfs = []
    for i in range(1, np.size(split_data)):
        df=pd.read_csv(
            io.StringIO(split_data[i]),
            sep=r'\s+',
            index_col=0,
        )
        dfs.append(df)
    op_df = pd.concat(dfs, axis=1)

    # EDITING LOG FILE TO ADD SOME HANDY PARAMETERS LIKE VGT and such
    test_saturation = pd.DataFrame()
    test_saturation[r"$\vert V_{Th} \vert$"] =  op_df.loc["Vth:"].astype("float").abs()
    test_saturation[r"$\vert V_{GS} \vert$"] =  op_df.loc["Vgs:"].astype("float").abs()
    test_saturation[r"$\vert V_{DS}+V_{Th} \vert$"] = op_df.loc["Vds:"].astype("float").abs() + (op_df.loc["Vth:"]).astype("float").abs()
    test_saturation[r"$\vert V_{GT}-V_{Th} \vert$"] = op_df.loc["Vgs:"].astype("float").abs() - (op_df.loc["Vth:"]).astype("float").abs()
    test_saturation["Saturation?"] = np.logical_and((test_saturation[r"$\vert V_{Th} \vert$"] < test_saturation[r"$\vert V_{GS} \vert$"]), (test_saturation[r"$\vert V_{GS} \vert$"] < test_saturation[r"$\vert V_{DS}+V_{Th} \vert$"]))
    test_saturation.sort_index(axis=0, inplace=True)
    test_saturation = test_saturation.T

    tot_df = pd.concat([test_saturation, op_df])
    tot_df.loc["Id:"] = tot_df.loc["Id:"].astype("float") * 1e6

    tot_df.to_csv(rf"{namepath}_op.csv")

    # VERIFY ANALYTICAL EQUATIONS
    Id = np.abs(float(tot_df["m1"].loc["Id:"]))
    Cgd1 = np.abs(float(tot_df["m1"].loc["dQgdVdb:"]))
    Cgd2 = np.abs(float(tot_df["m2"].loc["dQgdVdb:"]))
    Cgs1 = np.abs(float(tot_df["m1"].loc["dQgdVsb:"]))
    Cgb1 = np.abs(float(tot_df["m1"].loc["dQgdVgb:"]))
    gm1 = np.abs(float(tot_df["m1"].loc["Gm:"]))
    gm2 = np.abs(float(tot_df["m2"].loc["Gm:"]))
    gm3 = np.abs(float(tot_df["m3"].loc["Gm:"]))
    ro1 = 1/np.abs(float(tot_df["m1"].loc["Gds:"]))
    ro2 = 1/np.abs(float(tot_df["m2"].loc["Gds:"]))

    Cdb1 = np.abs(float(tot_df["m1"].loc["dQddVdb:"]))
    Cdb2 = np.abs(float(tot_df["m2"].loc["dQddVdb:"]))

    CFtot = Cf + Cgd1
    beta = CFtot / (CFtot + Cs + Cgs1) 
    L0 = beta * gm1 * 1/(1/ro1 + 1/ro2) 
    CLtot = Cdb1 + CL + Cdb2 + (1-beta)*CFtot + Cgd2
    CR = Cgs1 / (Cs + CFtot)
    AR = Wn * Ln + Wp * Lp
    Psig = ((1.8 - 2/(gm2/Id*1e6) - 2/(gm1/Id*1e6))/2)**2 / 2

    print(rf"CLtot = {CLtot*1e12:.2f}pF")
    print(rf"gmn/Id = {gm1/Id*1e6:.2f}")
    print(rf"gmp/Id = {gm2/Id*1e6:.2f}")
    print(rf"ID_branch={Id:.2f}uA")
    print(rf"CR={CR:.2f}")
    print(rf"A={AR*1e12:.2f} um2")
    print(rf"Full scale signal power={Psig:.3f}")

    Vo_ideal = Cs/CFtot * 10

    epsilon_s = 20 - (Vo_ideal - (1-(L0 / (1+L0)))*20)

    print(rf"epsilon_s = {epsilon_s/0.2:.2f}%")
    LTC.cleanup_files()

def transient(namepath, Cf, Cs, CL, Id, Wn, Ln, Wp, Lp):
    """
    Description
    -----------
    Do a transient simulation and export the step response graph with annotations

    Parameters
    ----------
    namepath : str 
        Full path to the circuit asc file, without the extension (.asc)
    Cf, Cs, CL, ... : float 
        Variables to pass to the circuit
    """
    LTC = run_circuit("tran", namepath, Cf, Cs, CL, Id, Wn, Ln, Wp, Lp)

    LTR = RawRead(rf"{namepath}_tran.raw")
    t = LTR.get_axis()  * 1e9
    Vo = LTR.get_trace('V(vo)')
    Vo = (Vo-Vo[0])*1e3
    
    # STEP RESPONSE (linear scale)
    fig, ax = plt.subplots(figsize=(3,2))
    ax.plot(t, Vo, label="$V_{o}$")
    ax.hlines([20, Vo[-1]],0,t[-1], "red", "--")

    ax.annotate(
        '',                      
        xy=(t[-1]*0.1, Vo[-1]),      
        xytext=(t[-1]*0.1, 20), 
        arrowprops=dict(arrowstyle="<->")
    )
    e_s = 20-Vo[-1]
    ax.annotate(
        rf'$\epsilon_s = {e_s:.2f} mV$',
        (t[int(0.15*np.size(t))], (20+Vo[-1])/2), 
        ha='left',
        va='center'
    )
    ax.annotate(
        rf"$\epsilon_s = {e_s / 20 * 100:.2f} \%$",
        xy=(t[-1]*0.3, 0),
    )
    print(rf"epsilon_s = {e_s:.2f}mV")
    print(rf"epsilon_s = {e_s / 20 * 100:.2f}%")

    ax.set_xlabel("Time [ns]")
    ax.set_ylabel("Voltage [mV]")
    ax.set_xlim(right=5)
    ax.set_title("Transient step response for 10mV ")
    plt.tight_layout()
    fig.savefig(rf"{namepath}_tran.pdf", transparent = True)

    # DYNAMIC ERROR (dB scale)
    dyn_error = abs((Vo-Vo[-1])/Vo[-1])
    fig, ax = plt.subplots(figsize=(3,2))
    ax.plot(t,20*np.log10(dyn_error+1e-9))
    ax.set_ylim(bottom=-80)
    ax.set_xlabel("Time [ns]")
    ax.set_ylabel("Dynamic error [dB]")
    ax.set_title("Dynamic error with settling time")

    ed = 0.1e-2
    idx = np.where(dyn_error <= ed)[0][0]
    t0, t1 = t[idx-1], t[idx]
    y0, y1 = dyn_error[idx-1], dyn_error[idx]
    ts = t0 + (ed - y0) * (t1 - t0) / (y1 - y0)

    ax.plot([ts],[-60], 'o')
    ax.annotate(
        rf"$t_s={ts:.2f}ns$",
        xy=(ts, -60),
        xytext=(0.5,0.5),
        textcoords='offset fontsize',

    )

    print(rf"ts = {ts:.2f} ns")

    plt.tight_layout()
    fig.savefig(rf"{namepath}_tran_error.pdf", transparent = True)

    LTC.cleanup_files()


def noise(namepath, Cf, Cs, CL, Id, Wn, Ln, Wp, Lp):
    """
    Description
    -----------
    Do an noise simulation, plot the result and determine the integrated rms noise

    Parameters
    ----------
    namepath : str 
        Full path to the circuit asc file, without the extension (.asc)
    Cf, Cs, CL, ... : float 
        Variables to pass to the circuit
    """
    LTC=run_circuit("noise", namepath, Cf, Cs, CL, Id, Wn, Ln, Wp, Lp)


    LTR = RawRead(rf"{namepath}_noise.raw")

    f = LTR.get_axis()
    Vonoise = LTR.get_trace("V(onoise)")

    fig,ax = plt.subplots(figsize=(3,2))
    ax.set_xlabel("Frequency")
    ax.set_ylabel("Noise [V/Hz]")

    ax.loglog(f, Vonoise, label="Total noise")

    formatter0=EngFormatter(unit='Hz')
    ax.xaxis.set_major_formatter(formatter0)
    noise_rms_uV = np.sqrt(np.abs((np.trapezoid(np.square(Vonoise),f)))) * 1e6
    print(rf"Vnrms = {noise_rms_uV} uV")
    ax.set_title(rf"Noise analysis with {noise_rms_uV:.2f} $\mu V_{{rms}}$")

    fig.savefig(rf"{namepath}_noise.pdf", transparent = True)

    LTC.cleanup_files()

def evaluate_all(filename, Cf=1, Cs=2, CL=1, Id=418.9, Wn=52.65, Ln=0.25, Wp=52.65, Lp=0.25):
    """
    Description
    -----------
    Overlapping function that calls the operating point, transient and noise simulation. Does not do in itself anything.

    Parameters
    ----------
    filename : str
        Name of the circuit asc file (without extension .asc and without the dir_path, just the name)
    Cf, Cs, CL : float 
        Capacitances in pF
    Id : float 
        Current in uA 
    Wn, Ln, Wp, Lp
        MOSFET sizes in um
    """
    print(rf".param Cf={Cf}p Cs={Cs}p CL = {CL}p Id={Id}u Wn={Wn}u Ln={Ln}u Wp={Wp}u Lp={Lp}u")
    Cf = Cf*1e-12
    Cs = Cs*1e-12
    CL = CL*1e-12

    Id=Id*1e-6

    Wn=Wn*1e-6
    Wp=Wp*1e-6
    Ln=Ln*1e-6
    Lp=Lp*1e-6

    namepath = os.path.join(dir_path, "Code", filename)
    print("-----------------------")
    print("Operating point")
    print("-----------------------")
    operating_point(namepath, Cf=Cf, Cs=Cs, CL=CL, Id=Id, Wn=Wn, Ln=Ln, Wp=Wp, Lp=Lp)
    
    print("-----------------------")
    print("Transient")
    print("-----------------------")
    transient(namepath, Cf=Cf, Cs=Cs, CL=CL, Id=Id, Wn=Wn, Ln=Ln, Wp=Wp, Lp=Lp)
    
    
    print("-----------------------")
    print("Noise")
    print("-----------------------")
    noise(namepath, Cf=Cf, Cs=Cs, CL=CL, Id=Id, Wn=Wn, Ln=Ln, Wp=Wp, Lp=Lp)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        # If called from MATLAB
        args = [float(x) for x in sys.argv[1:]]
        
        Cf=args[0]
        Cs=args[1]
        CL=args[2]
        Id=args[3]
        Wn=args[4]
        Ln=args[5]
        Wp=args[6]
        Lp=args[7]

        evaluate_all(filename="Circuit", Cf=Cf, Cs=Cs, CL=CL, Id=Id, Wn=Wn, Ln=Ln, Wp=Wp, Lp=Lp)
    else:
        ## Spice Simulated Value (direct)
        # evaluate_all(filename="Circuit", Cf=0.901955, Cs=2.0136, CL=2.0136, Id=500.753, Wn=216.638, Ln=0.218603, Wp=28.6718, Lp=0.270314)
        ## Spice Simulated Value (optimized)
        evaluate_all(filename="Circuit", Cf=0.901955, Cs=2.018, CL=1.99, Id=500, Wn=216.638, Ln=0.218603, Wp=28.68, Lp=0.270314)