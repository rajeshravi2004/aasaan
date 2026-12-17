"""Class 10 Maths and Science syllabus for the boards Aasaan covers.

Unit and section names follow the official textbooks:
- Tamil Nadu State Board (Samacheer Kalvi), 2024-25 / 2025-26 editions, tntextbooks.in
- NCERT (used by CBSE, UP Board and other state boards), rationalised 2023 edition, ncert.nic.in

Only names and section titles are kept here: they decide what the teacher model
writes questions about. No textbook text is copied into this project.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Unit:
    number: int
    name: str
    topics: tuple[str, ...]


@dataclass(frozen=True)
class Board:
    key: str                      # "tn" or "ncert"
    name: str
    languages: tuple[str, ...]    # mediums the board publishes in that Aasaan supports
    marks: dict                   # subject -> question mark values used in its exams


TN = Board("tn", "Tamil Nadu State Board", ("tamil", "english"),
           {"maths": (1, 2, 5, 8), "science": (1, 2, 4, 7)})
NCERT = Board("ncert", "NCERT / CBSE", ("hindi", "english"),
              {"maths": (1, 2, 3, 5), "science": (1, 2, 3, 5)})
BOARDS = {b.key: b for b in (TN, NCERT)}

SUBJECTS = ("maths", "science")


def _units(*rows) -> tuple[Unit, ...]:
    return tuple(Unit(i + 1, name, tuple(topics)) for i, (name, topics) in enumerate(rows))


SYLLABUS: dict[tuple[str, str], tuple[Unit, ...]] = {
    ("tn", "maths"): _units(
        ("Relations and Functions", [
            "ordered pairs and cartesian product", "relations", "functions and their representation",
            "types of functions (one-one, onto, bijection, constant, identity)",
            "composition of functions",
            "graphs of linear, quadratic, cubic and reciprocal functions"]),
        ("Numbers and Sequences", [
            "Euclid's division lemma and algorithm", "fundamental theorem of arithmetic",
            "modular arithmetic", "sequences", "arithmetic progression", "series",
            "geometric progression", "sum to n terms of a geometric progression",
            "special series (sum of n natural numbers, squares, cubes)"]),
        ("Algebra", [
            "simultaneous linear equations in three variables", "GCD and LCM of polynomials",
            "rational expressions", "square root of polynomials", "quadratic equations",
            "nature of roots and relation between roots and coefficients",
            "graph of variations", "quadratic graphs", "matrices"]),
        ("Geometry", [
            "similarity of triangles", "Thales theorem (basic proportionality theorem)",
            "angle bisector theorem", "Pythagoras theorem", "circles and tangents",
            "concurrency theorems (Ceva's and Menelaus' theorems)"]),
        ("Coordinate Geometry", [
            "area of a triangle", "area of a quadrilateral", "inclination and slope of a line",
            "equation of a straight line in various forms", "general form of a straight line",
            "parallel and perpendicular lines"]),
        ("Trigonometry", [
            "trigonometric identities", "heights and distances: angle of elevation",
            "heights and distances: angle of depression"]),
        ("Mensuration", [
            "surface area of cylinder, cone, sphere and hemisphere", "surface area of frustum",
            "volume of cylinder, cone, sphere, hemisphere and frustum",
            "volume and surface area of combined solids", "conversion of solids from one shape to another"]),
        ("Statistics and Probability", [
            "range and coefficient of range", "variance and standard deviation",
            "coefficient of variation", "probability of events", "algebra of events",
            "addition theorem of probability"]),
    ),
    ("tn", "science"): _units(
        ("Laws of Motion", [
            "force and inertia", "linear momentum", "Newton's first law", "Newton's second law and F = ma",
            "impulse", "Newton's third law", "conservation of linear momentum", "rocket propulsion",
            "Newton's law of gravitation", "mass, weight and acceleration due to gravity",
            "apparent weight and weightlessness"]),
        ("Optics", [
            "refraction of light and Snell's law", "refractive index", "scattering of light",
            "convex and concave lenses", "images formed by lenses", "lens formula and sign convention",
            "magnification", "power of a lens", "human eye and its defects", "microscope and telescope"]),
        ("Thermal Physics", [
            "temperature and its scales", "heat and thermal energy", "thermal expansion of solids, liquids and gases",
            "Boyle's law", "Charles's law", "Avogadro's law", "ideal gas equation"]),
        ("Electricity", [
            "electric current", "potential difference", "Ohm's law", "resistance and resistivity",
            "resistors in series", "resistors in parallel", "heating effect of current (Joule's law)",
            "electric power and energy", "domestic circuits, fuse and MCB", "LED bulb and LED television"]),
        ("Acoustics", [
            "sound waves and their characteristics", "speed of sound in different media",
            "reflection of sound", "echo and its conditions", "applications of reflection of sound",
            "Doppler effect"]),
        ("Nuclear Physics", [
            "radioactivity", "alpha, beta and gamma decay", "nuclear fission", "nuclear fusion",
            "uses of radioactivity", "radiation safety", "nuclear reactor"]),
        ("Atoms and Molecules", [
            "atomic mass and relative atomic mass", "molecular mass", "mole concept",
            "percentage composition", "Avogadro's hypothesis",
            "relationship between vapour density and molecular mass", "problems on mole concept"]),
        ("Periodic Classification of Elements", [
            "modern periodic law and periodic table", "periodic trends (atomic radius, ionisation energy, electronegativity)",
            "metallurgy terms and occurrence of ores", "metallurgy of aluminium", "metallurgy of copper",
            "metallurgy of iron", "alloys", "corrosion and its prevention"]),
        ("Solutions", [
            "solute, solvent and types of solutions", "solubility and factors affecting it",
            "mass percentage and volume percentage", "hydrated salts and water of crystallisation",
            "hygroscopic and deliquescent substances"]),
        ("Types of Chemical Reactions", [
            "combination and decomposition reactions", "displacement and double displacement reactions",
            "rate of a chemical reaction and factors affecting it", "chemical equilibrium",
            "ionic product of water", "pH and its calculation", "importance of pH in everyday life"]),
        ("Carbon and its Compounds", [
            "properties of organic compounds", "functional groups", "homologous series",
            "IUPAC nomenclature of organic compounds", "ethanol", "ethanoic acid", "soaps and detergents"]),
        ("Plant Anatomy and Plant Physiology", [
            "plant tissues and tissue systems", "internal structure of dicot and monocot roots",
            "internal structure of dicot and monocot stems", "internal structure of leaves",
            "photosynthesis", "mitochondria and cellular respiration", "aerobic and anaerobic respiration"]),
        ("Structural Organisation of Animals", [
            "leech: morphology and adaptations", "leech: digestive and excretory systems",
            "rabbit: digestive and respiratory systems", "rabbit: circulatory and nervous systems"]),
        ("Transportation in Plants and Circulation in Animals", [
            "absorption of water by root hairs", "transpiration", "ascent of sap", "translocation in phloem",
            "blood and its components", "blood vessels", "structure of the human heart",
            "blood pressure", "blood groups", "lymphatic system"]),
        ("Nervous System", [
            "structure of a neuron", "nerve impulse and synapse", "human brain", "spinal cord",
            "reflex action", "peripheral and autonomic nervous system"]),
        ("Plant and Animal Hormones", [
            "auxins and gibberellins", "cytokinins, abscisic acid and ethylene",
            "pituitary and thyroid glands", "pancreas and adrenal glands", "gonads and their hormones",
            "hormonal disorders"]),
        ("Reproduction in Plants and Animals", [
            "vegetative and asexual reproduction", "pollination and its agents", "fertilisation in plants",
            "human reproductive system", "gametogenesis", "menstrual cycle",
            "fertilisation to foetal development", "population explosion and family planning",
            "personal and reproductive hygiene"]),
        ("Genetics", [
            "Mendel's monohybrid cross", "dihybrid cross", "Mendel's laws",
            "chromosomes, DNA and genes", "structure and replication of DNA", "sex determination in humans",
            "mutations"]),
        ("Origin and Evolution of Life", [
            "theories of origin of life", "evidences of evolution", "Lamarckism", "Darwinism",
            "variation", "paleobotany and fossils", "ethnobotany"]),
        ("Breeding and Biotechnology", [
            "plant breeding and hybridisation", "mutation breeding and biofortification", "animal breeding",
            "genetic engineering and recombinant DNA", "stem cells", "DNA fingerprinting",
            "applications of biotechnology"]),
        ("Health and Diseases", [
            "tobacco, alcohol and drug abuse", "obesity and diet", "diabetes", "cancer", "AIDS",
            "healthy habits and prevention"]),
        ("Environmental Management", [
            "natural resources", "conservation of forests and wildlife", "renewable and non-renewable energy",
            "rainwater harvesting", "waste management", "sustainable development"]),
    ),
    ("ncert", "maths"): _units(
        ("Real Numbers", [
            "fundamental theorem of arithmetic", "HCF and LCM by prime factorisation",
            "proving numbers irrational"]),
        ("Polynomials", [
            "geometrical meaning of the zeroes of a polynomial",
            "relationship between zeroes and coefficients of a polynomial"]),
        ("Pair of Linear Equations in Two Variables", [
            "graphical method and consistency", "substitution method", "elimination method",
            "word problems on linear equations"]),
        ("Quadratic Equations", [
            "standard form of a quadratic equation", "solution by factorisation", "quadratic formula",
            "nature of roots and the discriminant", "word problems on quadratic equations"]),
        ("Arithmetic Progressions", [
            "nth term of an AP", "sum of first n terms of an AP", "word problems on AP"]),
        ("Triangles", [
            "similar figures", "basic proportionality theorem", "criteria for similarity of triangles"]),
        ("Coordinate Geometry", ["distance formula", "section formula"]),
        ("Introduction to Trigonometry", [
            "trigonometric ratios", "trigonometric ratios of specific angles", "trigonometric identities"]),
        ("Some Applications of Trigonometry", [
            "heights and distances: angle of elevation", "heights and distances: angle of depression"]),
        ("Circles", [
            "tangent to a circle", "number of tangents from a point",
            "lengths of tangents from an external point"]),
        ("Areas Related to Circles", ["area of a sector", "length of an arc", "area of a segment"]),
        ("Surface Areas and Volumes", [
            "surface area of combined solids", "volume of combined solids"]),
        ("Statistics", [
            "mean of grouped data", "mode of grouped data", "median of grouped data"]),
        ("Probability", [
            "theoretical probability", "complementary events", "problems with coins, dice and playing cards"]),
    ),
    ("ncert", "science"): _units(
        ("Chemical Reactions and Equations", [
            "writing and balancing chemical equations", "combination and decomposition reactions",
            "displacement and double displacement reactions", "oxidation and reduction",
            "corrosion and rancidity"]),
        ("Acids, Bases and Salts", [
            "properties of acids and bases", "indicators", "reactions of acids and bases with metals and carbonates",
            "neutralisation", "pH scale and its importance",
            "common salts: baking soda, washing soda, bleaching powder, plaster of Paris",
            "water of crystallisation"]),
        ("Metals and Non-metals", [
            "physical properties of metals and non-metals", "chemical properties of metals",
            "reactivity series", "ionic compounds", "extraction and refining of metals",
            "corrosion and its prevention"]),
        ("Carbon and its Compounds", [
            "covalent bonding in carbon", "catenation and tetravalency",
            "saturated and unsaturated hydrocarbons", "functional groups and homologous series",
            "nomenclature of carbon compounds", "chemical properties: combustion, oxidation, addition, substitution",
            "ethanol and ethanoic acid", "soaps and detergents"]),
        ("Life Processes", [
            "autotrophic nutrition and photosynthesis", "human digestive system", "respiration",
            "transportation in human beings", "transportation in plants", "excretion in humans and plants"]),
        ("Control and Coordination", [
            "nervous system and reflex arc", "human brain", "coordination in plants and tropisms",
            "hormones in animals"]),
        ("How do Organisms Reproduce?", [
            "importance of variation", "modes of asexual reproduction",
            "sexual reproduction in flowering plants", "human reproductive system", "reproductive health"]),
        ("Heredity", [
            "inherited traits and variation", "Mendel's contributions", "how traits are expressed",
            "sex determination"]),
        ("Light - Reflection and Refraction", [
            "reflection by spherical mirrors", "mirror formula and magnification",
            "refraction and refractive index", "refraction by spherical lenses",
            "lens formula, magnification and power"]),
        ("The Human Eye and the Colourful World", [
            "human eye and accommodation", "defects of vision and their correction",
            "refraction through a prism and dispersion", "atmospheric refraction", "scattering of light"]),
        ("Electricity", [
            "electric current and circuit", "potential difference", "Ohm's law",
            "factors affecting resistance and resistivity", "resistors in series and parallel",
            "heating effect of current", "electric power"]),
        ("Magnetic Effects of Electric Current", [
            "magnetic field and field lines", "field due to a straight wire, loop and solenoid",
            "force on a current-carrying conductor (Fleming's left-hand rule)", "domestic electric circuits"]),
        ("Our Environment", [
            "ecosystem and its components", "food chains and food webs", "trophic levels and the 10% law",
            "biological magnification", "ozone layer depletion", "waste management"]),
    ),
}


def topics(board: str, subject: str) -> list[tuple[Unit, str]]:
    """Every (unit, topic) pair for one board and subject."""
    return [(unit, topic) for unit in SYLLABUS[(board, subject)] for topic in unit.topics]
