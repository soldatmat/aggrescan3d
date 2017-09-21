import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
# import brewer2mpl
import numpy as np
import re, os, warnings
import logger


def params():  # set some parameters for nice plotting
    # bmap = brewer2mpl.get_map('Paired', 'qualitative', 7)
    # colors = bmap.mpl_colors
    # mpl.rcParams['axes.color_cycle'] = colors
    plt.rcParams['axes.facecolor'] = 'f5f5f5'
    plt.rcParams['axes.edgecolor'] = '0.45'
    plt.rcParams['axes.axisbelow'] = True
    plt.rcParams['axes.labelcolor'] = '0.45'
    plt.rcParams['text.color'] = '0.45'
    plt.rcParams['xtick.color'] = '0.45'
    plt.rcParams['ytick.color'] = '0.45'
    plt.rcParams['xtick.major.pad'] = 4
    plt.rcParams['ytick.major.pad'] = 5
    plt.rcParams['xtick.major.width'] = 1
    plt.rcParams['ytick.major.width'] = 1


def get_scores(out_file):
    agg_out_fh = open(out_file, "r")
    rec = re.compile(r"^(.*),(.*),(.*),(.*),(.*)$", re.M)
    dat = {}
    ii = {}

    d = rec.findall(agg_out_fh.read().replace("\r", ""))[1:]
    chains = [i[1] for i in d]
    chains = set(chains)
    rk = {}
    for e in chains:
        rk[e] = [i for i in d if i[1] == e]
        dat[e] = []
        ii[e] = 0
    itero = 1
    for l in d:
        if len(l) != 5:
            continue

        chain = l[1]
        label = l[3] + l[2]  # +l[1]
        yv = float(l[4])
        xv = ii[chain]
        xv = itero  # int(l[2])
        itero += 1
        if abs(yv) > 1e-30:
            dat[chain].append((xv, yv, label))
            ii[chain] += 1

    return dat

def makePlots(data=None,workDir=""):
    '''
    This assumes that everything went ok and both valid data and workDir are provided
    '''

    warnings.simplefilter("ignore")
    for chain in data.keys():
        data = data[chain]

        params()
        fig = plt.figure(figsize=(10, 6.6))
        ax = fig.add_subplot(1, 1, 1)
        # ax = fig.gca()
        x = np.array([l[0] for l in data])
        y = np.array([l[1] for l in data])
        l = np.array([l[2] for l in data])

        plt.xlabel("Residue")
        plt.ylabel("Score")
        plt.axhline(linewidth=1, color='0.45', linestyle='--')
        plt.xticks(x[1::10], l[1::10], rotation=35, fontsize='small')
        plt.title("A3D profile | chain " + chain)
        plt.axis(ymin=-4, ymax=4, xmin=min(x) - 2, xmax=max(x) + 2)
        plt.plot(x, y, linewidth=1.5, alpha=0.75, marker='o', mec='None')
        plt.grid(alpha=0.5, color='0.9', linewidth=1, linestyle='--')

        for x, y, l in zip(x, y, l):
            if float(y) > 0.0:
                plt.annotate(l, xy=(x, y), xytext=(1, 1), alpha=0.2, fontsize='small', gid="label_" + str(x),
                             textcoords='offset points')

        # fig.tight_layout()


        plt.savefig(os.path.join(workDir, "%s.png" % chain),format="png")
        plt.savefig(os.path.join(workDir, "%s.svg" % chain),format="svg")






