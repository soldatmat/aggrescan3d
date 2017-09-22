#!/usr/bin/env python

import sys
import os
import math
import csv
import logger

# minimum and maximum surface exposition to be considered
min_surf = 10
max_surf = 55
_name = "agg3D"

class Residue:
    def __init__(self, chain, resi, resn, coords, rsa, scoreMatrix):
        if chain == ' ':
            self.chain = '-'
        else:
            self.chain = chain
        self.resi = resi
        self.resn = get_one_letter(resn) # we store it in one-letter code
        self.coords = coords
        self.scoreMatrix = scoreMatrix
        self.agg_sup = self.calc_res_agg_fin(rsa=rsa)

    def __str__(self):
        return self.chain+self.resn

    def set_agg_fin(self, agg_dis_sum):
        self.agg_fin = self.agg_sup + agg_dis_sum

    def id(self):
        return self.chain+self.resn+self.resi

    def set_rsa(self,rsa):
        self.agg_sup = self.calc_res_agg_fin(rsa=rsa)

    def calc_res_agg_fin(self,rsa):
        if rsa < min_surf:
            return 0
        else:
            if rsa > max_surf:
                rsa = max_surf
            return float(self.scoreMatrix[self.resn]) * 0.0599 * math.exp(0.0521*rsa)

class Protein:
    def __init__(self, pdb_code, residues, tmpDir, maxDist):
        self.name = pdb_code
        self.residues = residues
        self.tmpDir=tmpDir
        self.maxDist=maxDist

    def __str__(self):
        return self.name

    def add_residue(self, res):
        self.residues.append(res)

    def change_res_rsa(self,resNumber,resID,rsa):
        if self.residues[resNumber].id() == resID:
            self.residues[resNumber].set_rsa(rsa)
        else:
            #This messages concern openSasa usage, as its the only case when this function would be called. For now.
            logger.critical(module_name=_name,msg="Error while parsing freeSasa output. Probably openSasa failed quietly."                                                   )
            logger.critical(module_name=_name,msg="Failed to assign rsa to %s proper id is: %s "% (resID,self.residues[resNumber].id()) +
                                                  "(ChainID, residue's one letter code, residue's ID)" )
            logger.exit_program(module_name=_name,msg="Failed to parse freeSasa output. Qutting.",traceback=False)

    def calc_agg_fin(self):
        '''
        Calculate the agg_dis_sum for every Residue in the Protein
        so that the final score of each Residue can be calculated
        '''
        dist_correction = -2.56 / self.maxDist
        for central in self.residues:
            agg_dis_sum = 0
            if not central.agg_sup == 0:
                for peripheric in self.residues:
                    dist = get_distance(central.coords, peripheric.coords)
                    if dist < self.maxDist and not dist == 0:
                        # AggDis = AggSup * 1.2915 * e^( dist_correction * distance)
                        agg_dis_sum += peripheric.agg_sup * 1.2915 * math.exp(dist_correction*dist)
            central.set_agg_fin(agg_dis_sum)

    def short_summary(self):
        '''
        Return a short summarized output and
        identify it with a leading "#"
        '''
        total_sum = 0
        maximum = 0
        minimum = 0
        pos_auc = 0
        neg_auc = 0
        prev_score = 0
        res_number = len(self.residues)
        for res in self.residues:
            total_sum += res.agg_fin
            if res.agg_fin > maximum:
                maximum = res.agg_fin
            if res.agg_fin < minimum:
                minimum = res.agg_fin
            if res.agg_fin != 0:
                if prev_score != 0:
                    auc = (res.agg_fin + prev_score)/2
                    if auc > 0:
                        pos_auc += abs(auc)
                    else:
                        neg_auc += abs(auc)
                total_auc = pos_auc - neg_auc
                prev_score = res.agg_fin
        return '#' + self.name + " " + ' '.join(str("%.4f" % round(val, 4))
                                            for val in (total_sum,
                                            total_sum/res_number,
                                            maximum,
                                            minimum,
                                            pos_auc))

    def long_output(self):
        '''
        Return the complete output and
        identify it with a leading "//"
        '''
        output = ""
        for res in self.residues:
            output+= '//'+" ".join((res.chain, res.resi, res.resn))+ " %.4f\n" % round(res.agg_fin, 4)
        return output

    def out_csv(self):
        '''
        Save the complete output in a csv file
        '''
        csv_file= os.path.join(self.tmpDir,"A3D.csv")
        c = csv.writer(open(csv_file, "a+"))
        if os.stat(csv_file).st_size==0:
            c.writerow(["protein","ch","resi","resn","score"])
        for res in self.residues:
            c.writerow([self.name,res.chain,res.resi,res.resn,"%.4f" % round(res.agg_fin, 4)])

    def get_residues(self):
        return self.residues

def get_one_letter(raw):
    '''Return the one letter code for a residue'''
    if len(raw) > 3:
        aa = raw[-3:]
    else:
        aa = raw

    three_letters = aa.capitalize()

    conversion = {"Ala": "A", "Arg": "R", "Asn": "N", "Asp": "D", "Cys": "C",
                  "Glu": "E", "Gln": "Q", "Gly": "G", "His": "H", "Ile": "I",
                  "Leu": "L", "Lys": "K", "Met": "M", "Phe": "F", "Pro": "P",
                  "Ser": "S", "Thr": "T", "Trp": "W", "Tyr": "Y", "Val": "V"}
    try:
        one_letter = conversion[three_letters]
    except KeyError:
        logger.warning(module_name=_name,
                       msg='Could not recognize the following residue symbol: "%s"'%(raw))
        one_letter = None
    return one_letter


def get_distance(a, b):
    '''
    Return the distance between two cartesian tri dimensional points
    '''
    return math.sqrt((a[0] - b[0])**2 +
                     (a[1] - b[1])**2 +
                     (a[2] - b[2])**2)

def parse_matrix(filename=''):
    '''
    Parse the matrix input into a dictionary
    '''
    with open(filename, 'r') as fh:
        matdict = {}
        for line in fh.readlines():
            if not line == '\n':
                pair = line.strip().split(" ")
                matdict[pair[0]] = pair[1]

    return matdict


def parse_naccess(pdbCode, tmpDir, scoreMatrix, maxDist):
    '''
    Parse the output of naccess into an object of class Protein
    '''
    with open(tmpDir + "/" + pdbCode + ".rsa", "r") as fh:
        rsa_dict = {line[3:8].strip() + # resn
                    line[8] +  # chain
                    line[9:16].strip(): # resi
                        float(line[22:28].strip()) # rsa
                            for line in fh.readlines()
                                if line.startswith('RES')}

    my_protein = Protein(pdb_code=pdbCode,residues= [],tmpDir=tmpDir,maxDist=maxDist)
    center_atom = 'CA' # atom to be considered the center of the residue

    with open(tmpDir+ '/'+pdbCode+ '.asa', 'r') as fh:
        for line in fh.readlines():
            # use data only from alpha carbons
            if line[12:16].strip() == center_atom:
                # extract the data according to the characteristics of the pdb format
                my_chain = line[21]
                my_resi = line[22:29].strip()
                my_resn = line[17:20].strip()
                x = float(line[30:38].strip())
                y = float(line[38:46].strip())
                z = float(line[46:54].strip())
                res_id = my_resn + my_chain + my_resi
                my_rsa = rsa_dict[res_id]
                my_protein.add_residue(Residue(chain=my_chain,
                                              resi=my_resi,
                                              resn=my_resn,
                                              coords=(x, y, z),
                                              rsa=my_rsa,
                                              scoreMatrix=scoreMatrix))
    return my_protein

def parse_freesasa(pdbCode='',workDir='',filename='sasa.out',scoreMatrix='',maxDist=''):
    myProtein = Protein(pdb_code=pdbCode,residues= [],tmpDir=workDir,maxDist=maxDist)
    residueCount = 0
    central_atom = 'CA'  # atom to be considered the center of the residue
    with open(os.path.join(workDir,filename),'r') as f:
        for line in f:
            if line.startswith("ATOM "): #this is the same as naccess asa file
                if line[12:16].strip() == central_atom:
                    # extract the data according to the characteristics of the pdb format
                    my_chain = line[21]
                    my_resi = line[22:29].strip()
                    my_resn = line[17:20].strip()
                    x = float(line[30:38].strip())
                    y = float(line[38:46].strip())
                    z = float(line[46:54].strip())
                    myProtein.add_residue(Residue(chain=my_chain,
                                                  resi=my_resi,
                                                  resn=my_resn,
                                                  coords=(x, y, z),
                                                  rsa=0,
                                                  scoreMatrix=scoreMatrix))
            elif line.startswith("RES"): #equivalent to naccess rsa file
                thisID = line[8] + get_one_letter(line[3:8].strip()) + line[9:16].strip()
                rsa =   float(line[22:28].strip())
                myProtein.change_res_rsa(resNumber=residueCount,resID=thisID,rsa=rsa)
                residueCount += 1

    return myProtein


def run(pdbFile='',matFile='',maxDist='',tmpDir='',naccess=False):
    scoreMatrix = parse_matrix(filename=matFile)
    pdbCode = pdbFile.split(".")[0]
    if naccess:
        my_protein = parse_naccess(pdbCode=pdbCode,tmpDir=tmpDir,scoreMatrix=scoreMatrix,maxDist=maxDist)
    else:
        my_protein = parse_freesasa(pdbCode=pdbCode,workDir=tmpDir,scoreMatrix=scoreMatrix,maxDist=maxDist)
    my_protein.calc_agg_fin()
    my_protein.out_csv()
    shortSummary = my_protein.short_summary()+"\n"
    longSummary = my_protein.long_output()
    return shortSummary + longSummary

