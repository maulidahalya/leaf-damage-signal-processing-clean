#!/usr/bin/env python3
"""Refresh revised manuscript tables and supporting statistics from pipeline outputs."""
from __future__ import annotations
import argparse,json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats
ROOT=Path(__file__).resolve().parent
SEED=2026
NBOOT=5000
NPERM=10000

def perm_rho(x,y):
    rx=stats.rankdata(x).astype(float); ry=stats.rankdata(y).astype(float)
    rx-=rx.mean(); ry-=ry.mean(); den=np.sqrt((rx**2).sum()*(ry**2).sum())
    rho=float(rx@ry/den); rng=np.random.default_rng(SEED)
    perm=np.vstack([rng.permutation(ry) for _ in range(NPERM)])
    p=float(((np.abs((perm@rx)/den)>=abs(rho)-1e-12).sum()+1)/(NPERM+1))
    return rho,p

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--computed-dir',type=Path,default=ROOT/'results')
    a=ap.parse_args(); out=a.computed_dir
    leaf=pd.read_csv(out/'per_leaf_results.csv'); corr=pd.read_csv(out/'correlation_results.csv')
    if len(leaf)!=10 or len(corr)!=5: raise ValueError('Expected ten leaves and five correlations.')
    cols=['leaf','perforation_pct','necrotic_pct','margin_deficit_pct','total_damage_pct','lesion_count','RHF_x1e3','spectral_scale_pct_leaf_length']
    t1=leaf[cols].copy(); mean={'leaf':'MEAN'}
    for c in cols[1:]: mean[c]=float(leaf[c].mean())
    pd.concat([t1,pd.DataFrame([mean])],ignore_index=True).to_csv(ROOT/'paper_reference_table1.csv',index=False,float_format='%.6f')
    t2=pd.DataFrame({'signal_descriptor':corr.signal_descriptor,'reference':corr.reference_measure,'spearman_rho':corr.spearman_rho,'permutation_p':corr.permutation_p_10000,
      'bootstrap_95ci':[f'[{x:.6f}, {y:.6f}]' for x,y in zip(corr.bootstrap_95CI_low,corr.bootstrap_95CI_high)],
      'loo_range':[f'[{x:.6f}, {y:.6f}]' for x,y in zip(corr.LOO_min,corr.LOO_max)]})
    t2.to_csv(ROOT/'paper_reference_table2.csv',index=False,float_format='%.6f')
    rows=[]
    for m in ['total_damage_pct','perforation_pct','necrotic_pct','margin_deficit_pct']:
      v=leaf[m].to_numpy(float); rng=np.random.default_rng(SEED); ix=rng.integers(0,len(v),size=(NBOOT,len(v))); b=v[ix].mean(axis=1)
      rows.append({'metric':m,'n_leaves':len(v),'mean':v.mean(),'sd':v.std(ddof=1),'bootstrap_95ci_low':np.percentile(b,2.5),'bootstrap_95ci_high':np.percentile(b,97.5),'minimum':v.min(),'maximum':v.max(),'bootstrap_resamples':NBOOT,'seed':SEED})
    pd.DataFrame(rows).to_csv(out/'leaf_level_bootstrap_summary.csv',index=False,float_format='%.6f')
    metrics=cols[1:]
    def compare(ref,outpath):
      if not ref.exists(): return
      r=pd.read_csv(ref); r=r[r.leaf.astype(str).str.startswith('L')]
      j=leaf.merge(r,on='leaf',how='left',suffixes=('_computed','_manuscript'))
      for m in metrics: j[m+'_absolute_difference']=(j[m+'_computed']-j[m+'_manuscript']).abs()
      j.to_csv(outpath,index=False,float_format='%.6f')
    compare(ROOT/'paper_reference_table1.csv',out/'comparison_to_paper.csv')
    compare(ROOT/'paper_reference_table1_original.csv',out/'comparison_to_original_manuscript.csv')
    rho,p=perm_rho(leaf.perforation_pct.to_numpy(float),leaf.necrotic_pct.to_numpy(float))
    diff=leaf.RHF_x1e3.to_numpy(float)-leaf.RHF_reconstructed_x1e3.to_numpy(float)
    w=stats.wilcoxon(leaf.RHF_x1e3,leaf.RHF_reconstructed_x1e3,method='exact')
    rot=pd.read_csv(out/'rotation_scale_invariance.csv'); sens=pd.read_csv(out/'threshold_sensitivity.csv')
    morph=pd.read_csv(out/'lesion_morphology_tests.csv'); run=json.loads((out/'run_summary.json').read_text())
    support={'n_leaves':10,'total_lesion_objects':int(leaf.lesion_count.sum()),'perforated_lesion_objects':int(leaf.perforated_lesion_count.sum()),'necrotic_lesion_objects':int(leaf.necrotic_lesion_count.sum()),
      'perforation_necrotic_fraction_association':{'spearman_rho':rho,'permutation_p_10000':p},
      'contour_rhf_observed_vs_reconstructed':{'wilcoxon_W':float(w.statistic),'exact_p':float(w.pvalue),'median_observed_minus_reconstructed_x1e3':float(np.median(diff)),'observed_greater_count':int((diff>0).sum())},
      'rotation_scale_invariance':{'median_RHF_CV_pct':float(rot.RHF_CV_pct.median()),'maximum_RHF_CV_pct':float(rot.RHF_CV_pct.max()),'maximum_leaf':str(rot.loc[rot.RHF_CV_pct.idxmax(),'leaf'])},
      'threshold_sensitivity':{'mean_damage_k3':float(sens.loc[(sens.k-3).abs().idxmin(),'mean_total_damage_pct']),'mean_damage_k4':float(sens.loc[(sens.k-4).abs().idxmin(),'mean_total_damage_pct']),'mean_damage_k5':float(sens.loc[(sens.k-5).abs().idxmin(),'mean_total_damage_pct']),'minimum_pairwise_rank_spearman':float(sens.minimum_pairwise_rank_spearman.min())},
      'perforation_rim_contrast':run.get('perforation_rim_contrast',{}),'lesion_morphology_tests':morph.to_dict(orient='records'),'threshold_k':4,'random_seed':SEED}
    (out/'manuscript_supporting_statistics.json').write_text(json.dumps(support,indent=2)+'\n')
    print('Manuscript tables refreshed from the latest computed outputs.')
if __name__=='__main__': main()
