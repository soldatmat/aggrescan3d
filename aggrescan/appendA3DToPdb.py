import re,os
import logger


def doMagic(a3d="",pdb="",workDir=""):
    rec = re.compile(r"^(.*),(.*),(.*),(.*),(.*)$",re.M)
    aa_dict ={'A': 'ALA', 'R': 'ARG','N': 'ASN','D': 'ASP','C': 'CYS','E': 'GLU',
            'Q': 'GLN','G': 'GLY','H': 'HIS','I': 'ILE','L': 'LEU','K': 'LYS',
            'M': 'MET','F': 'PHE','P': 'PRO','S': 'SER','T':'THR','W': 'TRP',
            'Y': 'TYR', 'V': 'VAL','X': 'UNK'}

    with open(a3d,"r") as agg_out_fh:
        with open(pdb,"r") as p:
           block = p.read()
           d = rec.findall(agg_out_fh.read().replace("\r",""))[1:]
           for r in d:
               aa = aa_dict[r[3]]
               v = "%6.2f" %(float(r[4]))
               resa = "%3s %1s%4s" % (aa,r[1],r[2])
               #resa = "%3s %1s%4d" % (aa,r[1],int(r[2]))
               block =  re.sub(r'(?<=^ATOM.{13}'+resa+'.{34})(.*)$', v, block, flags=re.M)

           logger.to_file(filename=os.path.join(workDir,"output.pdb"),content=block)
