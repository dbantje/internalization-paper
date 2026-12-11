"""
Static configuration shared by the data collection script and the plotting scripts.

Contains everything that describes *what* is plotted (which runs belong to which
scenario label, which REMIND variables and labels make up each plot) but no code
that reads data or draws figures. Keeping it separate allows collect_data.py to
derive the set of variables that has to be extracted from the raw run output
without importing any plotting code.
"""

# directory holding the REMIND run folders (outside this repository)
REMIND_OUTPUT_DIR = "/p/tmp/davidba/internalization_develop/remind/output/"

# directory holding the aggregated LCA outputs, outside the run folders: it contains a
# {version} and a {version}_noIntervs subfolder, each with one subfolder per run folder
LCA_OUTPUT_DIR = "/p/tmp/davidba/internalization_develop/analysis/lca_output/"

# scenario label -> substring identifying the run folder, {version} is the version token
RUN_PATTERNS = {
    "NPi": "SSP2-NPi2025",
    "NPi+Internalization": "only-nonCC-{version}",
    "2°C": "SSP2-PkBudg1000",
    "2°C+Internalization": "combined-{version}",
    "1.5°C": "SSP2-PkBudg750",
    "1.5°C+Internalization": "combined750-{version}",
}

# scenario labels of the without-interventions twins, read from {version}_noIntervs
NO_INTERVENTIONS_PATTERNS = {
    "NPi*": "SSP2-NPi2025",
    "NPi+Internalization*": "only-nonCC-no-interventions-{version}",
    "2°C*": "SSP2-PkBudg1000",
    "2°C+Internalization*": "combined-no-interventions-{version}",
    "1.5°C*": "SSP2-PkBudg750",
    "1.5°C+Internalization*": "combined750-no-interventions-{version}",
}

# sensitivity runs of the SI, collected into cached datasets of their own so that the
# headline plots, which draw every scenario column they are given, never see them

# coupling frequency of the LCA loop: how many iterations run with fixed environmental costs
# before they are updated again
COUPLING_FREQUENCY_RUNS = {f"freq{n}": f"only-nonCC-freq{n}-{{version}}" for n in range(1, 6)}

# temporal ramp of the external costs: the years between which the cost multipliers rise
# linearly from zero to their full value, explored on a grid of start years and ramp lengths
RAMP_STARTS = (2025, 2030, 2035)
RAMP_SPANS = (5, 10, 15, 20)


def ramp_label(start, span):
    """Scenario label of the ramp variant starting in `start` and reaching full costs in `start + span`."""
    return f"start{start}-end{start + span}"


# the ramp variant the headline scenarios use, which the grid of variants is plotted
# as differences to
RAMP_REFERENCE = ramp_label(2025, 10)

EXTERNAL_COST_RAMP_RUNS = {
    ramp_label(start, span): f"only-nonCC-{ramp_label(start, span)}-{{version}}"
    for start in RAMP_STARTS for span in RAMP_SPANS
}

# the aggregation levels of the lca_costs_{level}[_{iteration}].csv files in the lca folder
LCA_COST_LEVELS = ("SE", "FE")

# coupling frequency whose converged costs the convergence curves of all variants are divided by
LCA_COST_REFERENCE = "freq3"

# model years whose costs are compared, the ones before the external costs start would only add
# flat lines at the normalization value
LCA_COST_YEARS = (2030, 2040, 2050, 2060)

# converged costs no smaller than this, since dividing by a cost that never rises above zero
# turns a run's rounding noise into enormous ratios
LCA_COST_MIN_REFERENCE = 0.01

# the spread of the parameter combinations a panel collects, drawn as a band around its median
LCA_COST_INTERVAL = 95

# colors of the years the costs are split by, kept clear of the colors of the two levels
LCA_COST_YEAR_COLORS = ("#55a868", "#c44e52", "#8172b2", "#937860")


def coupling_frequency_every(label):
    """Iterations a coupling frequency run keeps the environmental costs fixed."""
    return int(label[len("freq"):])


def coupling_frequency_title(label):
    """Name of a coupling frequency run, saying how often it updates the environmental costs."""
    every = coupling_frequency_every(label)

    return (f"{label}: every iteration" if every == 1
            else f"{label}: every {every} iterations")


# lowcosts/highcosts sensitivity runs can be registered here as well; they are drawn
# with dashed/dotted line styles (see utils.get_linestyles)

# the scenario order used for line plot legends and bar plot groups
SCEN_ORDER = list(RUN_PATTERNS.keys())

# each scenario and its internalization variant share a color; the internalization variant
# is drawn dashed (see utils.get_linestyles)
SCEN_CMAP = {
    "NPi": "#d62728",
    "NPi+Internalization": "#d62728",
    "2°C": "#ff7f0e",
    "2°C+Internalization": "#ff7f0e",
    "1.5°C": "#2ca02c",
    "1.5°C+Internalization": "#2ca02c",
}

# the without-interventions twins keep the color of their parent and are drawn dashed
SCEN_CMAP_NO_INTERVENTIONS = {
    "NPi*": "#d62728",
    "NPi+Internalization*": "#d62728",
    "2°C*": "#ff7f0e",
    "2°C+Internalization*": "#ff7f0e",
    "1.5°C*": "#2ca02c",
    "1.5°C+Internalization*": "#2ca02c",
}

# scenario columns used for the bar plots unless --all is given
SCENARIOS_BARPLOT = list(RUN_PATTERNS.keys())

# reference scenarios that the difference plots are made against
REF_SCENARIOS = ["NPi", "2°C"]

# the scenario families, i.e. the scenario labels without their internalization variants
SCEN_FAMILIES = [scen for scen in SCEN_ORDER if "+Internalization" not in scen]

# the policy states every scenario family is plotted in by the indexed midpoint plot: the
# without-interventions baseline, the run with interventions and the run with full
# internalization, but not the internalization run without interventions (see
# plotlib.lines.POLICY_STATE_STYLES for the line styles they are drawn in)
POLICY_STATE_SCENARIOS = [scen for base in SCEN_FAMILIES
                          for scen in (f"{base}*", base, f"{base}+Internalization")]

# climate action scenario paired with the combined scenario built on top of it, used by the
# decomposition waterfalls and the sector difference small multiples
CLIMATE_COMBINATIONS = [("2°C", "2°C+Internalization"), ("1.5°C", "1.5°C+Internalization")]


def internalization_pairs(scenarios):
    """
    Pairs of (scenario, scenario+Internalization) for the given scenario names, used to
    shade the difference between the two lines of each pair.
    """
    scenarios = set(scenarios)

    return [(base, f"{base}+Internalization") for base in SCEN_ORDER
            if base in scenarios and f"{base}+Internalization" in scenarios]


def order_scenarios(scenarios):
    """
    Returns the given scenario names in SCEN_ORDER (with the without-interventions twin
    following its parent), appending any other names, e.g. sensitivity runs, at the end.

    Parameters:
    scenarios (iterable): Scenario names to order.

    Returns:
    list: The names in legend order.
    """
    scenarios = list(scenarios)
    preferred = [scen for base in SCEN_ORDER for scen in (base, f"{base}*")]
    known = [scen for scen in preferred if scen in scenarios]
    rest = [scen for scen in scenarios if scen not in known]

    return known + sorted(rest)

# token used for each climate action scenario in the file names of the impact waterfalls
CLIMATE_FILE_TOKENS = {"2°C": "2C", "1.5°C": "1p5C"}

# the bars of the waterfalls that compare single scenarios to the reference run of the plot year
# (see plots/main/energy_difference_waterfall.py), per climate action family and dataset: the energy
# panels show the runs whose model output differs, while the impact panels also show the
# without-interventions states, the interventions making a difference for the impacts though not for
# the model output those twins share with their parent
DIFFERENCE_WATERFALL_BARS = {
    climate: {
        "energy": [climate, "NPi+Internalization", combined],
        "impacts": [f"{climate}*", "NPi+Internalization*", "NPi", combined],
    }
    for climate, combined in CLIMATE_COMBINATIONS
}

# the scenario the difference waterfalls measure their bars from, shown for the base year as the
# first bar and for the plot year as the zero the bars are drawn from
DIFFERENCE_WATERFALL_REFERENCE = "NPi*"


def difference_bar_row(scenario, year):
    """
    The name of the row, and of the bar, that `scenario` reaches in `year` in the data of the
    difference waterfalls. Naming the rows by scenario and year lets one scenario appear twice, once
    for the year the differences are measured from and once for the base year.
    """
    return f"{scenario} ({year})"


# the unit the difference to the reference run is shown in for each endpoint of the impact
# waterfalls: the midpoints of an endpoint are summed in DALY and species-years, which the labels
# bring to millions and thousands, the factors being the ones the endpoint lines use
DIFFERENCE_WATERFALL_UNITS = {
    "human health": {"unit": "million DALY / yr", "conv_factor": 1e-6},
    "ecosystem quality": {"unit": "species loss (thousands)", "conv_factor": 1e-3},
}


# the three ReCiPe 2016 endpoints, in the order the plots use them
ENDPOINTS = ["human health", "ecosystem quality", "natural resources"]

# the endpoints that get a panel of their own in the impact waterfalls
WATERFALL_ENDPOINTS = ["human health", "ecosystem quality"]

# the emissions variable the climate change impacts of the impact waterfalls are taken from
# instead of the climate change midpoint of the LCA output
GHG_VAR = "Emi|GHG"

# ReCiPe 2016 characterization factors of climate change per endpoint, per kg CO2-equiv of the
# emissions of a model year. Emi|GHG is reported in Mt CO2-equiv/yr, so the factors are applied
# to the emissions after converting them to kg.
MT_TO_KG = 1e9
GHG_CLIMATE_CF = {"human health": 9.3e-07, "ecosystem quality": 2.8e-09}

# the year shown by the plots that compare scenarios at a single point in time
PLOT_YEAR = 2060

# last year of the historical model period; line plots draw it as a single black line
HIST_END = 2025

POPULATION_VAR = "Population"

EMISSIONS_VAR = "Emi|CO2|w/ Bunkers|LULUCF national accounting"
ADDITIONAL_ES_COST_VAR = "Policy Cost|Additional Total Energy System Cost"
CONSUMPTION_LOSS_VAR = "Policy Cost|Consumption Loss|Relative to Reference Consumption"

# the absolute variables the two policy cost variables above are differences of, used by the
# internalization grid, where relative changes to a base scenario that is zero by construction
# would otherwise be undefined
CONSUMPTION_VAR = "Consumption"
ES_COST_VAR = "Energy system costs"

# absolute variables that are additionally divided by population to get "|per capita" variants
ABS_VARIABLES = [
    "UE|Buildings|Heating",
    "UE|Buildings|non-Heating|Electricity|Appliances and Lighting",
    "UE|Buildings|non-Heating|Electricity|ICT",
    "UE|Buildings|non-Heating|Electricity|Space Cooling",
    "ES|Transport|Freight|Road",
    "ES|Transport|Freight|Rail",
    "ES|Transport|Freight|Domestic Shipping",
    "ES|Transport|Bunkers|Freight|International Shipping",
    "ES|Transport|Pass|Rail",
    "ES|Transport|Pass|Road",
    "ES|Transport|Pass|Aviation",
    "ES|Transport|Pass|Non-motorized",
]

# absolute variables that the model only reports in pieces which the plots compare as one:
# the components are summed into the combined variable before per-capita variants are derived
ES_COMBINATIONS = {
    "ES|Transport|Freight|Shipping": [
        "ES|Transport|Freight|Domestic Shipping",
        "ES|Transport|Bunkers|Freight|International Shipping",
    ],
}

# the per-capita variants of ABS_VARIABLES, grouped by the script that plots them
UE_PER_CAPITA_VARS = [v + "|per capita" for v in ABS_VARIABLES if v.startswith("UE|")]
ES_PASS_PER_CAPITA_VARS = [v + "|per capita" for v in ABS_VARIABLES if v.startswith("ES|") and "Pass" in v]
ES_FREIGHT_PER_CAPITA_VARS = [v + "|per capita" for v in ABS_VARIABLES if v.startswith("ES|") and "Freight" in v]

# industry variables that are already per-capita in the model output
INDUSTRY_PER_CAPITA_VARS = [
    "Production|Industry|Steel|per-capita",
    "Production|Industry|Cement|per-capita",
    "Value Added|Industry|Chemicals|per-capita",
    "Value Added|Industry|Other Industry|per-capita",
]

ES_TRANSPORT_PANELS = {
    "ES|Transport|Pass|Road|per capita": "Passengers: Road",
    "ES|Transport|Pass|Rail|per capita": "Passengers: Rail",
    "ES|Transport|Pass|Aviation|per capita": "Passengers: Aviation",
    "ES|Transport|Freight|Road|per capita": "Freight: Road",
    "ES|Transport|Freight|Rail|per capita": "Freight: Rail",
    "ES|Transport|Freight|Shipping|per capita": "Freight: Shipping",
}

UE_BUILDINGS_PANELS = {
    "UE|Buildings|Heating|per capita": "Heating",
    "UE|Buildings|non-Heating|Electricity|Appliances and Lighting|per capita": "Appliances and Lighting",
    "UE|Buildings|non-Heating|Electricity|ICT|per capita": "ICT",
    "UE|Buildings|non-Heating|Electricity|Space Cooling|per capita": "Space Cooling",
}

INDUSTRY_PANELS = {
    "Production|Industry|Steel|per-capita": "Steel (production)",
    "Production|Industry|Cement|per-capita": "Cement (production)",
    "Value Added|Industry|Chemicals|per-capita": "Chemicals (value added)",
    "Value Added|Industry|Other Industry|per-capita": "Other Industry (value added)",
}

# the midpoint category the last panel of the emissions and impacts policy step lines reports on
# its own, beside the endpoints the other panels show
MATERIAL_RESOURCES_MIDPOINT = "material resources"

# where the label of a difference arrow goes (see plotlib.lines._delta_arrows), per scenario
# family: the labels are wider than the arrows stand apart, so the panels that can spare the room
# to the right spread them around the arrows ...
DELTA_LABELS_SPREAD = {"NPi": "right", "2°C": "above", "1.5°C": "below"}

# ... and the material resources panel, whose labels are the longest of all, hangs every label
# below the arrow it belongs to, starting at that arrow rather than centered on it; since the
# three arrows end at very different values, the labels sit at different heights anyway
DELTA_LABELS_BELOW = {family: "below-left" for family in SCEN_FAMILIES}


def policy_step_panels(emissions, endpoints, material_resources):
    """
    The panels of the emissions and impacts policy step lines, in the layout
    plotlib.lines.combined_policy_lines expects, so that the variants of that figure (with and
    without the difference arrows) share one description of units and titles.

    Parameters:
    emissions (DataFrame): Model output of the headline runs, holding EMISSIONS_VAR.
    endpoints (DataFrame): Endpoint impacts, e.g. from plotlib.lca.policy_step_endpoint_totals.
    material_resources (DataFrame): The impacts of MATERIAL_RESOURCES_MIDPOINT.

    Returns:
    list: One panel dict per panel, in the order the panels are laid out.
    """
    return [
        {"data": emissions, "variable": EMISSIONS_VAR,
         "title": "CO2 emissions", "ylabel": "Gt CO2/year", "kind": "emissions",
         "conv_factor": 1e-3, "delta_unit": " Gt", "delta_labels": DELTA_LABELS_SPREAD},
        {"data": endpoints, "variable": "human health",
         "title": "Human health impacts", "ylabel": "million DALY / yr", "kind": "policy steps",
         "conv_factor": 1e-6, "delta_unit": " M DALY", "delta_labels": DELTA_LABELS_SPREAD},
        {"data": endpoints, "variable": "ecosystem quality",
         "title": "Ecosystem quality impacts", "ylabel": "species loss (thousands)",
         "kind": "policy steps", "conv_factor": 1e-3, "delta_unit": " k species",
         "delta_labels": DELTA_LABELS_SPREAD},
        # ReCiPe characterizes mineral and metal resources as USD2013, 1 kg Cu-eq = 0.23 USD2013
        {"data": material_resources, "variable": MATERIAL_RESOURCES_MIDPOINT,
         "title": "Material Resource Use", "ylabel": "Gt Cu-eq/year", "kind": "policy steps",
         "conv_factor": 1e-12 / 0.23, "delta_unit": " Gt Cu-eq",
         "delta_labels": DELTA_LABELS_BELOW},
    ]

# the decades of the internalization change grid: one bar group per span, whose bars are the
# relative changes averaged over the model years within it
REDUCTION_SPANS = {
    "2030-2040": (2030, 2035, 2040),
    "2040-2050": (2040, 2045, 2050),
    "2050-2060": (2050, 2055, 2060),
}

# the panels of the internalization change grid, grouped into the blocks that share a panel
# background color, each block with its color and its variable-to-panel-title mapping, in the
# order the panels are laid out
INTERNALIZATION_REDUCTION_GROUPS = {
    "Policy cost": {
        "color": "#f2f2f2",
        "vars": {CONSUMPTION_VAR: "Consumption", ES_COST_VAR: "Energy system costs"},
    },
    "Transport": {"color": "#e7f0f8", "vars": ES_TRANSPORT_PANELS},
    "Buildings": {"color": "#fbf0e2", "vars": UE_BUILDINGS_PANELS},
    "Industry": {"color": "#e9f3e9", "vars": INDUSTRY_PANELS},
}

# the model years integrated over by the cumulative variant of the change grid, which drops the
# time dimension by comparing trapezoidal sums instead of per-year relative changes
CUMSUM_YEARS = tuple(range(2030, 2061, 5))

# the bars of the cumulative grid: every sequence relative to the cumulative value of NPi, of
# which only the internalization variant appears
CUMSUM_BARS = ["NPi+Internalization", "2°C", "2°C+Internalization",
               "1.5°C", "1.5°C+Internalization"]

# the bars collected into the groups drawn next to each other, named after the climate action
# scenario whose cumulative value they are all divided by, and whose internalization variant
# within the group the change through internalization is reported as text for
CUMSUM_BAR_GROUPS = {
    "NPi": ("NPi+Internalization",),
    "2°C": ("2°C", "2°C+Internalization"),
    "1.5°C": ("1.5°C", "1.5°C+Internalization"),
}

# the internalization variants keep the color of their sequence but faint and hatched, the way
# the line plots draw them dashed
CUMSUM_HATCH = "///"

PE_VARS = {
    "PE|+|Coal": "PE|Coal",
    "PE|+|Oil": "PE|Oil",
    "PE|+|Gas": "PE|Gas",
    "PE|+|Biomass": "PE|Biomass",
    "PE|+|Geothermal": "PE|Geothermal",
    "PE|+|Nuclear": "PE|Nuclear",
    "PE|+|Hydro": "PE|Hydro",
    "PE|+|Wind": "PE|Wind",
    "PE|+|Solar": "PE|Solar",
}

ELEC_VARS = {
    "SE|Electricity|Coal|+|w/o CC": "SE|Electricity|Coal|w/o CCS",
    "SE|Electricity|Coal|+|w/ CC": "SE|Electricity|Coal|w/ CCS",
    "SE|Electricity|+|Oil": "SE|Electricity|Oil",
    "SE|Electricity|Gas|+|w/o CC": "SE|Electricity|Gas|w/o CCS",
    "SE|Electricity|Gas|+|w/ CC": "SE|Electricity|Gas|w/ CCS",
    "SE|Electricity|Biomass|+|w/o CC": "SE|Electricity|Biomass|w/o CCS",
    "SE|Electricity|Biomass|+|w/ CC": "SE|Electricity|Biomass|w/ CCS",
    "SE|Electricity|+|Geothermal": "SE|Electricity|Geothermal",
    "SE|Electricity|+|Nuclear": "SE|Electricity|Nuclear",
    "SE|Electricity|+|Hydro": "SE|Electricity|Hydro",
    "SE|Electricity|Wind|+|Offshore": "SE|Electricity|Wind|Offshore",
    "SE|Electricity|Wind|+|Onshore": "SE|Electricity|Wind|Onshore",
    "SE|Electricity|Solar|+|PV": "Solar|PV",
    "SE|Electricity|Solar|+|CSP": "Solar|CSP",
    "SE|Electricity|+|Hydrogen": "SE|Electricity|Hydrogen",
}

HEAT_VARS = {
    "SE|Heat|+|Coal": "SE|Heat|Oil",
    "SE|Heat|+|Gas": "SE|Heat|Gas",
    "SE|Heat|+|Biomass": "SE|Heat|Biomass",
    "SE|Heat|+|Geothermal": "SE|Heat|Geothermal",
}

HYDROGEN_VARS = {
    "SE|Hydrogen|Coal|+|w/o CC": "Coal|w/o CCS",
    "SE|Hydrogen|Coal|+|w/ CC": "Coal|w/ CCS",
    "SE|Hydrogen|Gas|+|w/o CC": "Gas|w/o CCS",
    "SE|Hydrogen|Gas|+|w/ CC": "Gas|w/ CCS",
    "SE|Hydrogen|Biomass|+|w/o CC": "Biomass|w/o CCS",
    "SE|Hydrogen|Biomass|+|w/ CC": "Biomass|w/ CCS",
    "SE|Hydrogen|+|Electricity": "SE|Hydrogen|Other",
}

SOLIDS_VARS = {
    "SE|Solids|+|Coal": "Coal",
    "SE|Solids|+|Biomass": "PE|Biomass|w/ CCS",
    "SE|Solids|+|Traditional Biomass": "Biomass|w/o CCS",
}

LIQUIDS_VARS = {
    "SE|Liquids|Fossil|+|Coal": "SE|Liquids|Coal",
    "SE|Liquids|Fossil|+|Gas": "SE|Liquids|Gas",
    "SE|Liquids|Fossil|+|Oil": "SE|Liquids|Oil",
    "SE|Liquids|+|Biomass": "SE|Liquids|Biomass",
    "SE|Liquids|+|Hydrogen": "Hydrogen",
}

FE_VARS = {
    "FE|Industry|+|Solids": "FE|Industry|+|Solids",
    "FE|Buildings|+|Solids": "FE|Buildings|+|Solids",
    "FE|Industry|+|Liquids": "FE|Industry|+|Liquids",
    "FE|Buildings|+|Liquids": "FE|Buildings|+|Liquids",
    "FE|Transport|+|Liquids": "FE|Transport|+|Liquids",
    "FE|Industry|+|Gases": "FE|Industry|+|Gases",
    "FE|Buildings|+|Gases": "FE|Buildings|+|Gases",
    "FE|Transport|+|Gases": "FE|Transport|+|Gases",
    "FE|Buildings|+|Heat": "FE|Buildings|+|Heat",
    "FE|Industry|+|Heat": "FE|Industry|+|Heat",
    "FE|Industry|+|Hydrogen": "FE|Industry|+|Hydrogen",
    "FE|Buildings|+|Hydrogen": "FE|Buildings|+|Hydrogen",
    "FE|Transport|+|Hydrogen": "FE|Transport|+|Hydrogen",
    "FE|Industry|+|Electricity": "FE|Industry|+|Electricity",
    "FE|Buildings|+|Electricity": "FE|Buildings|+|Electricity",
    "FE|Transport|+|Electricity": "FE|Transport|+|Electricity",
    "FE|++|CDR": "FE|++|CDR",
}

# for the waterfall, group the stack segments by carrier and order the shades within
# each carrier from dark to light (dict order is the bottom-to-top stacking order)
FE_VARS_WATERFALL = {
    "FE|Industry|+|Solids": "FE|Industry|+|Solids",
    "FE|Buildings|+|Solids": "FE|Buildings|+|Solids",
    "FE|Industry|+|Liquids": "FE|Industry|+|Liquids",
    "FE|Transport|+|Liquids": "FE|Transport|+|Liquids",
    "FE|Buildings|+|Liquids": "FE|Buildings|+|Liquids",
    "FE|Industry|+|Gases": "FE|Industry|+|Gases",
    "FE|Transport|+|Gases": "FE|Transport|+|Gases",
    "FE|Buildings|+|Gases": "FE|Buildings|+|Gases",
    "FE|Industry|+|Heat": "FE|Industry|+|Heat",
    "FE|Buildings|+|Heat": "FE|Buildings|+|Heat",
    "FE|Industry|+|Electricity": "FE|Industry|+|Electricity",
    "FE|Transport|+|Electricity": "FE|Transport|+|Electricity",
    "FE|Buildings|+|Electricity": "FE|Buildings|+|Electricity",
    "FE|Industry|+|Hydrogen": "FE|Industry|+|Hydrogen",
    "FE|Transport|+|Hydrogen": "FE|Transport|+|Hydrogen",
    "FE|Buildings|+|Hydrogen": "FE|Buildings|+|Hydrogen",
    "FE|++|CDR": "FE|++|CDR",
}

# the biomass feedstocks the primary energy of PE|+|Biomass is produced from, for the waterfall
# that decomposes the biomass stack of the PE and FE waterfalls one level further
BIOMASS_VARS_WATERFALL = {
    "PE|Production|Biomass|1st Generation|+|SugarAndStarch": "1st Gen|Sugary",
    "PE|Production|Biomass|1st Generation|+|Sunflowers_PalmOil_others": "1st Gen|Oily",
    "PE|Production|Biomass|Lignocellulosic|+|Energy Crops": "Lignocellulosic|Energy Crops",
    "PE|Production|Biomass|Lignocellulosic|+|Residues": "Lignocellulosic|Residues",
}

FE_SECTOR_VARS = {
    "Transport": [
        "FE|Transport|Liquids|+|Biomass",
        "FE|Transport|Liquids|+|Fossil",
        "FE|Transport|Liquids|+|Hydrogen",
        "FE|Transport|Gases|+|Biomass",
        "FE|Transport|Gases|+|Fossil",
        "FE|Transport|Gases|+|Hydrogen",
        "FE|Transport|+|Electricity",
        "FE|Transport|+|Hydrogen",
    ],
    "Buildings": [
        "FE|Buildings|Solids|+|Biomass",
        "FE|Buildings|Solids|+|Fossil",
        "FE|Buildings|Liquids|+|Biomass",
        "FE|Buildings|Liquids|+|Fossil",
        "FE|Buildings|Liquids|+|Hydrogen",
        "FE|Buildings|Gases|+|Biomass",
        "FE|Buildings|Gases|+|Fossil",
        "FE|Buildings|Gases|+|Hydrogen",
        "FE|Buildings|+|Heat",
        "FE|Buildings|+|Hydrogen",
        "FE|Buildings|Heating|Electricity|Heat pump",
        "FE|Buildings|Heating|Electricity|Resistance",
        "FE|Buildings|non-Heating|Electricity|Appliances and Lighting",
        "FE|Buildings|non-Heating|Electricity|ICT",
        "FE|Buildings|non-Heating|Electricity|Space Cooling",
    ],
    "Steel": [
        "FE|Industry|Steel|Solids|+|Biomass",
        "FE|Industry|Steel|Solids|+|Fossil",
        "FE|Industry|Steel|Liquids|+|Biomass",
        "FE|Industry|Steel|Liquids|+|Fossil",
        "FE|Industry|Steel|Liquids|+|Hydrogen",
        "FE|Industry|Steel|Gases|+|Biomass",
        "FE|Industry|Steel|Gases|+|Fossil",
        "FE|Industry|Steel|Gases|+|Hydrogen",
        "FE|Industry|Steel|+|Electricity",
        "FE|Industry|Steel|+|Hydrogen",
    ],
    "Cement": [
        "FE|Industry|Cement|Solids|+|Biomass",
        "FE|Industry|Cement|Solids|+|Fossil",
        "FE|Industry|Cement|Liquids|+|Biomass",
        "FE|Industry|Cement|Liquids|+|Fossil",
        "FE|Industry|Cement|Liquids|+|Hydrogen",
        "FE|Industry|Cement|Gases|+|Biomass",
        "FE|Industry|Cement|Gases|+|Fossil",
        "FE|Industry|Cement|Gases|+|Hydrogen",
        "FE|Industry|Cement|+|Electricity",
        "FE|Industry|Cement|+|Hydrogen",
    ],
    "Chemicals": [
        "FE|Industry|Chemicals|Solids|+|Biomass",
        "FE|Industry|Chemicals|Solids|+|Fossil",
        "FE|Industry|Chemicals|Liquids|+|Biomass",
        "FE|Industry|Chemicals|Liquids|+|Fossil",
        "FE|Industry|Chemicals|Liquids|+|Hydrogen",
        "FE|Industry|Chemicals|Gases|+|Biomass",
        "FE|Industry|Chemicals|Gases|+|Fossil",
        "FE|Industry|Chemicals|Gases|+|Hydrogen",
        "FE|Industry|Chemicals|+|Electricity",
        "FE|Industry|Chemicals|+|Hydrogen",
    ],
    "Other Industry": [
        "FE|Industry|Other Industry|Solids|+|Biomass",
        "FE|Industry|Other Industry|Solids|+|Fossil",
        "FE|Industry|Other Industry|Liquids|+|Biomass",
        "FE|Industry|Other Industry|Liquids|+|Fossil",
        "FE|Industry|Other Industry|Liquids|+|Hydrogen",
        "FE|Industry|Other Industry|Gases|+|Biomass",
        "FE|Industry|Other Industry|Gases|+|Fossil",
        "FE|Industry|Other Industry|Gases|+|Hydrogen",
        "FE|Industry|Other Industry|+|Electricity",
        "FE|Industry|Other Industry|+|Hydrogen",
        "FE|Industry|Other Industry|+|Heat",
    ],
    "CDR": [
        "FE|CDR|Liquids|+|Biomass",
        "FE|CDR|Liquids|+|Fossil",
        "FE|CDR|Liquids|+|Hydrogen",
        "FE|CDR|Gases|+|Biomass",
        "FE|CDR|Gases|+|Fossil",
        "FE|CDR|Gases|+|Hydrogen",
        "FE|CDR|+|Electricity",
        "FE|CDR|+|Hydrogen",
        "FE|CDR|+|Heat",
    ],
}

# the industry subsectors shown as columns of the final energy by carrier grids, with their
# variables taken from FE_SECTOR_VARS
INDUSTRY_SUBSECTORS = ["Steel", "Cement", "Chemicals", "Other Industry"]

INDUSTRY_SUBSECTOR_VARS = {sector: FE_SECTOR_VARS[sector] for sector in INDUSTRY_SUBSECTORS}

# FE_SECTOR_VARS with the four industry subsectors summed into a single "Industry" sector,
# leaving the four sectors of the 2x2 variant of the sector difference plots
FE_SECTOR_VARS_COMBINED_INDUSTRY = {
    "Transport": FE_SECTOR_VARS["Transport"],
    "Buildings": FE_SECTOR_VARS["Buildings"],
    "Industry": [v for subsector in INDUSTRY_SUBSECTORS for v in FE_SECTOR_VARS[subsector]],
    "CDR": FE_SECTOR_VARS["CDR"],
}

CARRIER_ORDER = [
    "Solids|Fossil", "Solids|Biomass",
    "Liquids|Fossil", "Liquids|Biomass", "Liquids|Hydrogen",
    "Gases|Fossil", "Gases|Biomass", "Gases|Hydrogen",
    "Heat", "Hydrogen",
    "Heating|Electricity|Heat pump", "Heating|Electricity|Resistance",
    "non-Heating|Electricity|Appliances and Lighting", "non-Heating|Electricity|ICT",
    "non-Heating|Electricity|Space Cooling",
    "Electricity",
]


def fe_carrier_key(var):
    """
    Maps a final energy variable name to its energy carrier key, e.g.
    FE|Industry|Steel|Solids|+|Fossil -> Solids|Fossil and
    FE|Buildings|Heating|Electricity|Heat pump -> Heating|Electricity|Heat pump.
    """
    parts = var.split("|")
    if parts[1] == "Industry":
        rest = parts[3:]
    else:
        rest = parts[2:]
    if "+" in rest:
        i = rest.index("+")
        return "|".join(rest[:i] + rest[i + 1:])
    return "|".join(rest)


# the final energy variables of FE_VARS collected by the energy carrier they price, for the
# plots that stack the carriers instead of the sector-carrier combinations
FE_CARRIER_STACKS = {}
for var in FE_VARS:
    FE_CARRIER_STACKS.setdefault(fe_carrier_key(var), []).append(var)


# all variables that have to be present in the collected scenario data for the
# plots to work, including those of the currently commented-out plots
ALL_PLOT_VARIABLES = sorted(
    {EMISSIONS_VAR, ADDITIONAL_ES_COST_VAR, CONSUMPTION_LOSS_VAR, POPULATION_VAR,
     CONSUMPTION_VAR, ES_COST_VAR, GHG_VAR}
    | set(ABS_VARIABLES)
    | set(INDUSTRY_PER_CAPITA_VARS)
    | set(PE_VARS)
    | set(ELEC_VARS)
    | set(HEAT_VARS)
    | set(HYDROGEN_VARS)
    | set(SOLIDS_VARS)
    | set(LIQUIDS_VARS)
    | set(FE_VARS)
    | set(FE_VARS_WATERFALL)
    | set(BIOMASS_VARS_WATERFALL)
    | {v for vars in FE_SECTOR_VARS.values() for v in vars}
)
