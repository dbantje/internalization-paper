import os

outputdir = "/p/tmp/davidba/internalization_develop/remind/output"
example_run = "SSP2-combined-v0p8p8_2026-10-21_09.42.04"
gdxpath = os.path.join(outputdir, example_run, "fulldata.gdx")

cmd = "gdxdump {} output=tempfile.csv symb=vm_prodSE format=csv".format(
    gdxpath
)

os.system(cmd)