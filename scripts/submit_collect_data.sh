#!/bin/bash
#SBATCH --partition=standard
#SBATCH --qos=short
#SBATCH --job-name=collect_data
#SBATCH --output=runs_output/%x-%j.out 
#SBATCH --error=runs_output/%x-%j.err
#SBATCH --account=remind-r
#SBATCH --cpus-per-task=4
#SBATCH --time=00-01:00:00

echo "------------------------------------------------------------"
echo "SLURM JOB ID: $SLURM_JOBID"
echo "------------------------------------------------------------"
module load anaconda
source activate scenarioLCA

srun python collect_data.py "$@"