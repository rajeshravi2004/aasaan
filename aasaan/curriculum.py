"""Syllabus for the classes, boards and subjects Aasaan covers.

- Class 10: Maths and Science.
- Class 11 and 12: Maths, Physics and Chemistry.

Unit and section names follow the official textbooks:
- Tamil Nadu State Board (Samacheer Kalvi), 2024-25 / 2025-26 editions, tntextbooks.in
- NCERT (used by CBSE, UP Board and other state boards), rationalised 2023 edition, ncert.nic.in

Every unit list and topic was checked against the textbook PDFs (contents pages and
section text). Only names and section titles are kept here: they decide what the teacher model
writes questions about. No textbook text is copied into this project.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Unit:
    number: int
    name: str
    topics: tuple[str, ...]


STANDARDS = (10, 11, 12)
COURSES = {10: ("maths", "science"), 11: ("maths", "physics", "chemistry"), 12: ("maths", "physics", "chemistry")}
SUBJECTS = ("maths", "science", "physics", "chemistry")


@dataclass(frozen=True)
class Board:
    key: str                      # "tn" or "ncert"
    name: str
    languages: tuple[str, ...]    # mediums the board publishes in that Aasaan supports
    marks: dict                   # (standard, subject) -> question mark values used in its exams

    def marks_for(self, standard: int, subject: str) -> tuple[int, ...]:
        return self.marks[(standard, subject)]


def _marks(class_10: dict, higher: tuple[int, ...]) -> dict:
    marks = {(10, subject): values for subject, values in class_10.items()}
    marks.update({(standard, subject): higher for standard in (11, 12) for subject in COURSES[standard]})
    return marks


# Class 11/12: TN Higher Secondary papers use 1, 2, 3 and 5 marks; CBSE adds 4-mark case-based questions.
TN = Board("tn", "Tamil Nadu State Board", ("tamil", "english"),
           _marks({"maths": (1, 2, 5, 8), "science": (1, 2, 4, 7)}, (1, 2, 3, 5)))
NCERT = Board("ncert", "NCERT / CBSE", ("hindi", "english"),
              _marks({"maths": (1, 2, 3, 5), "science": (1, 2, 3, 5)}, (1, 2, 3, 4, 5)))
BOARDS = {b.key: b for b in (TN, NCERT)}


def _units(*rows) -> tuple[Unit, ...]:
    return tuple(Unit(i + 1, name, tuple(topics)) for i, (name, topics) in enumerate(rows))


SYLLABUS: dict[tuple[str, int, str], tuple[Unit, ...]] = {
    ("tn", 10, "maths"): _units(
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
    ("tn", 10, "science"): _units(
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
    ("ncert", 10, "maths"): _units(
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
    ("ncert", 10, "science"): _units(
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
    # ---------------------------------------------------------------- Tamil Nadu, Class 11
    ("tn", 11, "maths"): _units(
        ("Sets, Relations and Functions", [
            "sets and operations on sets", "cartesian product", "relations and their types (reflexive, symmetric, transitive, equivalence)",
            "functions: domain, co-domain and range", "one-one, onto and bijective functions",
            "composition and inverse of functions", "graphs of functions and graphing through transformations"]),
        ("Basic Algebra", [
            "real number system", "absolute value and its equations and inequalities", "linear inequalities",
            "quadratic functions and their roots", "polynomial functions and the remainder theorem",
            "rational functions and partial fractions", "exponents and radicals", "logarithms and their properties"]),
        ("Trigonometry", [
            "radian and degree measure", "trigonometric functions and identities", "compound angles",
            "multiple and sub-multiple angles", "sum-to-product and product-to-sum formulas", "conditional identities",
            "trigonometric equations", "properties of a triangle: sine rule, cosine rule, projection formula",
            "solution of triangles and Heron's formula", "inverse trigonometric functions (introduction)"]),
        ("Combinatorics and Mathematical Induction", [
            "fundamental principles of counting", "factorial notation", "permutations",
            "permutations with repetition and restrictions", "combinations",
            "principle of mathematical induction"]),
        ("Binomial Theorem, Sequences and Series", [
            "binomial theorem for a positive integer index", "general term and middle term",
            "arithmetic, geometric and harmonic progressions", "arithmetic, geometric and harmonic means",
            "binomial theorem for a rational index", "exponential and logarithmic series"]),
        ("Two Dimensional Analytical Geometry", [
            "locus of a point", "straight lines in various forms", "angle between two straight lines",
            "distance from a point to a line and between parallel lines", "family of straight lines",
            "pair of straight lines"]),
        ("Matrices and Determinants", [
            "types of matrices", "algebra of matrices", "transpose, symmetric and skew-symmetric matrices",
            "determinants and their properties", "factor theorem for determinants", "product of determinants",
            "area of a triangle using determinants", "singular and non-singular matrices"]),
        ("Vector Algebra - I", [
            "scalars and vectors", "types of vectors", "addition of vectors and multiplication by a scalar",
            "position vectors and the section formula", "resolution of vectors", "direction cosines and direction ratios",
            "scalar (dot) product", "vector (cross) product"]),
        ("Differential Calculus - Limits and Continuity", [
            "limit of a function", "left-hand and right-hand limits", "standard limits",
            "continuity of a function", "types of discontinuity"]),
        ("Differential Calculus - Differentiability and Methods of Differentiation", [
            "derivative from first principles", "differentiability and continuity", "derivatives of standard functions",
            "product, quotient and chain rules", "implicit differentiation", "logarithmic differentiation",
            "differentiation of parametric functions", "higher order derivatives"]),
        ("Integral Calculus", [
            "integration as the reverse of differentiation", "standard integrals", "properties of indefinite integrals",
            "integration by substitution", "integration by parts", "integration using partial fractions",
            "integrals of the forms 1/(a² ± x²) and 1/√(a² ± x²)"]),
        ("Introduction to Probability Theory", [
            "classical definition of probability", "axioms of probability", "addition theorem",
            "conditional probability", "multiplication theorem and independent events",
            "total probability and Bayes' theorem"]),
    ),
    ("tn", 11, "physics"): _units(
        ("Nature of Physical World and Measurement", [
            "SI units", "measurement of length, mass and time", "errors in measurement", "propagation of errors",
            "significant figures", "dimensions and dimensional analysis", "applications of dimensional analysis"]),
        ("Kinematics", [
            "frames of reference", "scalars and vectors", "addition and components of vectors",
            "scalar and vector products", "position, displacement, velocity and acceleration",
            "equations of uniformly accelerated motion", "motion under gravity", "motion graphs",
            "projectile motion", "uniform circular motion", "relative velocity"]),
        ("Laws of Motion", [
            "Newton's laws of motion", "free body diagrams", "Lami's theorem", "impulse and conservation of momentum",
            "static and kinetic friction", "angle of friction and angle of repose", "rolling friction",
            "dynamics of circular motion and centripetal force", "banking of roads", "centrifugal force"]),
        ("Work, Energy and Power", [
            "work done by a constant and a variable force", "kinetic energy and the work-energy theorem",
            "gravitational and elastic potential energy", "conservative and non-conservative forces",
            "conservation of mechanical energy", "motion in a vertical circle", "power",
            "elastic and inelastic collisions", "coefficient of restitution"]),
        ("Motion of System of Particles and Rigid Bodies", [
            "centre of mass", "torque and angular momentum", "equilibrium of rigid bodies", "moment of inertia",
            "parallel and perpendicular axis theorems", "radius of gyration", "rotational dynamics",
            "conservation of angular momentum", "rolling motion"]),
        ("Gravitation", [
            "Newton's law of gravitation", "Kepler's laws", "gravitational field and potential",
            "acceleration due to gravity and its variation", "escape speed", "satellites and orbital speed",
            "energy of an orbiting satellite", "geostationary satellites", "weightlessness"]),
        ("Properties of Matter", [
            "stress, strain and Hooke's law", "moduli of elasticity and Poisson's ratio", "elastic potential energy",
            "pressure in fluids and Pascal's law", "buoyancy and Archimedes' principle", "viscosity and Stokes' law",
            "terminal velocity", "surface tension and capillarity", "equation of continuity",
            "Bernoulli's theorem and its applications", "Reynolds number"]),
        ("Heat and Thermodynamics", [
            "heat and temperature", "thermal expansion", "specific heat capacity and calorimetry", "latent heat",
            "conduction, convection and radiation", "Stefan-Boltzmann law and Wien's law", "Newton's law of cooling",
            "zeroth and first laws of thermodynamics", "isothermal, adiabatic, isobaric and isochoric processes",
            "work done in thermodynamic processes and PV diagrams", "second law of thermodynamics",
            "heat engines, Carnot engine and refrigerators"]),
        ("Kinetic Theory of Gases", [
            "postulates of kinetic theory", "pressure exerted by an ideal gas", "kinetic interpretation of temperature",
            "rms, mean and most probable speeds", "degrees of freedom and the law of equipartition",
            "specific heat capacities of gases", "mean free path", "Brownian motion"]),
        ("Oscillations", [
            "periodic and oscillatory motion", "simple harmonic motion", "displacement, velocity and acceleration in SHM",
            "phase", "spring-mass system", "simple pendulum", "energy in SHM", "damped and forced oscillations, resonance"]),
        ("Waves", [
            "transverse and longitudinal waves", "terms used in wave motion", "speed of transverse and longitudinal waves",
            "Newton's formula and Laplace's correction", "superposition and interference", "beats",
            "stationary waves in strings", "organ pipes (open and closed)", "intensity and loudness", "Doppler effect"]),
    ),
    ("tn", 11, "chemistry"): _units(
        ("Basic Concepts of Chemistry and Chemical Calculations", [
            "classification of matter", "atomic and molecular masses", "mole concept and Avogadro number",
            "gram equivalent concept", "empirical and molecular formulae", "stoichiometry and limiting reagent",
            "oxidation number", "balancing redox reactions"]),
        ("Quantum Mechanical Model of Atom", [
            "dual nature of matter and de Broglie equation", "Heisenberg's uncertainty principle",
            "Schrödinger wave equation (qualitative)", "quantum numbers", "shapes of orbitals", "energy of orbitals",
            "Aufbau principle, Pauli exclusion principle and Hund's rule", "electronic configuration",
            "stability of half-filled and completely filled orbitals"]),
        ("Periodic Classification of Elements", [
            "development of the periodic table", "IUPAC names of elements with atomic number above 100",
            "atomic radius and ionic radius", "ionisation energy", "electron affinity", "electronegativity",
            "periodic trends in chemical properties", "diagonal relationship and anomalous properties of second period elements"]),
        ("Hydrogen", [
            "position of hydrogen in the periodic table", "isotopes of hydrogen", "preparation and properties of hydrogen",
            "water and heavy water", "hardness of water", "hydrogen peroxide", "hydrides", "hydrogen bonding"]),
        ("Alkali and Alkaline Earth Metals", [
            "general characteristics of alkali metals", "anomalous properties of lithium",
            "sodium carbonate, sodium hydroxide and sodium bicarbonate", "biological importance of sodium and potassium",
            "general characteristics of alkaline earth metals", "anomalous properties of beryllium",
            "calcium oxide, calcium hydroxide, gypsum and plaster of Paris"]),
        ("Gaseous State", [
            "Boyle's, Charles's, Gay-Lussac's and Avogadro's laws", "ideal gas equation",
            "Dalton's law of partial pressures", "Graham's law of diffusion", "deviation from ideal behaviour and compressibility factor",
            "van der Waals equation", "critical constants and liquefaction of gases"]),
        ("Thermodynamics", [
            "system, surroundings and state functions", "internal energy and the first law", "enthalpy",
            "enthalpies of formation, combustion and neutralisation", "Hess's law", "lattice energy and Born-Haber cycle",
            "spontaneity and entropy", "second law of thermodynamics", "Gibbs free energy", "third law of thermodynamics"]),
        ("Physical and Chemical Equilibrium", [
            "physical equilibrium", "law of mass action", "Kp and Kc and the relation between them",
            "heterogeneous equilibria", "applications of the equilibrium constant", "reaction quotient",
            "Le Chatelier's principle", "van't Hoff equation"]),
        ("Solutions", [
            "types of solutions", "concentration terms: molality, molarity, normality, mole fraction",
            "solubility of gases and Henry's law", "Raoult's law", "ideal and non-ideal solutions",
            "relative lowering of vapour pressure", "elevation of boiling point and depression of freezing point",
            "osmotic pressure", "abnormal molar mass and van't Hoff factor"]),
        ("Chemical Bonding", [
            "Kossel-Lewis approach and octet rule", "ionic bond and lattice energy", "covalent bond and Lewis structures",
            "formal charge", "resonance", "VSEPR theory and shapes of molecules", "valence bond theory and hybridisation",
            "molecular orbital theory, bond order and magnetic behaviour", "polarity of bonds and Fajans' rules", "metallic bond"]),
        ("Fundamentals of Organic Chemistry", [
            "classification of organic compounds", "functional groups", "IUPAC nomenclature",
            "structural isomerism and stereoisomerism", "detection of elements (Lassaigne's test)",
            "purification: crystallisation, distillation, chromatography", "quantitative estimation of elements"]),
        ("Basic Concepts of Organic Reactions", [
            "homolytic and heterolytic bond fission", "carbocations, carbanions and free radicals",
            "electrophiles and nucleophiles", "inductive, resonance, electromeric effects and hyperconjugation",
            "substitution, addition, elimination and rearrangement reactions", "oxidation and reduction in organic chemistry"]),
        ("Hydrocarbons", [
            "alkanes: preparation, properties and conformations", "alkenes: preparation and properties",
            "Markovnikov's rule and peroxide effect", "alkynes: preparation and properties", "aromaticity",
            "benzene: structure and electrophilic substitution", "directive influence of substituents"]),
        ("Haloalkanes and Haloarenes", [
            "classification and nomenclature", "preparation of haloalkanes", "SN1 and SN2 mechanisms",
            "elimination reactions", "preparation and properties of haloarenes", "Grignard reagent",
            "polyhalogen compounds and their effects"]),
        ("Environmental Chemistry", [
            "atmospheric pollution", "greenhouse effect and global warming", "acid rain", "smog",
            "ozone depletion", "water pollution and BOD", "soil pollution", "green chemistry"]),
    ),
    # ---------------------------------------------------------------- Tamil Nadu, Class 12
    ("tn", 12, "maths"): _units(
        ("Applications of Matrices and Determinants", [
            "adjoint and inverse of a matrix", "properties of the inverse", "elementary row operations and rank of a matrix",
            "solving linear systems by the matrix inversion method", "Cramer's rule", "Gaussian elimination method",
            "consistency of a system by the rank method", "homogeneous linear systems"]),
        ("Complex Numbers", [
            "algebra of complex numbers", "conjugate and modulus", "geometry and loci in the complex plane",
            "polar and Euler forms", "de Moivre's theorem", "nth roots of a complex number and roots of unity"]),
        ("Theory of Equations", [
            "relation between roots and coefficients (Vieta's formulae)", "formation of polynomial equations",
            "nature of roots", "equations with complex or irrational roots in conjugate pairs",
            "roots of higher degree polynomials", "reciprocal equations", "Descartes' rule of signs"]),
        ("Inverse Trigonometric Functions", [
            "domain and range of inverse trigonometric functions", "principal values", "graphs of inverse trigonometric functions",
            "properties of inverse trigonometric functions"]),
        ("Two Dimensional Analytical Geometry - II", [
            "equation of a circle", "tangents and normals to a circle", "parabola", "ellipse", "hyperbola",
            "parametric forms of conics", "tangents and normals to conics", "real-life applications of conics"]),
        ("Applications of Vector Algebra", [
            "geometric applications of dot and cross products", "scalar triple product", "vector triple product",
            "equation of a straight line in space", "angle between two lines", "shortest distance between skew lines",
            "equation of a plane", "angle between planes", "distance from a point to a plane",
            "intersection of a line and a plane"]),
        ("Applications of Differential Calculus", [
            "derivative as a rate of change", "tangents and normals", "Rolle's theorem and Lagrange's mean value theorem",
            "Taylor's and Maclaurin's series", "indeterminate forms and L'Hôpital's rule",
            "increasing and decreasing functions", "local and absolute maxima and minima",
            "concavity and points of inflection", "optimization problems"]),
        ("Differentials and Partial Derivatives", [
            "linear approximation and differentials", "absolute, relative and percentage errors",
            "functions of several variables", "partial derivatives", "homogeneous functions and Euler's theorem"]),
        ("Applications of Integration", [
            "definite integral as the limit of a sum", "fundamental theorems of integral calculus",
            "properties of definite integrals", "Bernoulli's formula", "improper integrals and the gamma function",
            "reduction formulae", "area of a region bounded by curves", "volume of a solid of revolution"]),
        ("Ordinary Differential Equations", [
            "order and degree", "formation of differential equations", "variables separable method",
            "homogeneous differential equations", "first order linear differential equations",
            "applications: growth and decay, Newton's law of cooling"]),
        ("Probability Distributions", [
            "random variables", "probability mass function", "probability density function",
            "cumulative distribution function", "mathematical expectation and variance", "binomial distribution"]),
        ("Discrete Mathematics", [
            "binary operations and their properties", "mathematical logic and statements", "truth tables",
            "logical equivalence", "tautology and contradiction"]),
    ),
    ("tn", 12, "physics"): _units(
        ("Electrostatics", [
            "Coulomb's law", "electric field and field lines", "electric dipole", "electric potential and potential energy",
            "equipotential surfaces", "Gauss's law and its applications", "conductors and dielectrics",
            "capacitors and capacitance", "capacitors in series and parallel", "energy stored in a capacitor",
            "action of points and Van de Graaff generator"]),
        ("Current Electricity", [
            "drift velocity and mobility", "Ohm's law and resistivity", "temperature dependence of resistance",
            "resistors in series and parallel", "colour code of carbon resistors", "emf and internal resistance",
            "Kirchhoff's rules", "Wheatstone bridge and metre bridge", "potentiometer",
            "Joule's law and electric power", "thermoelectric effect"]),
        ("Magnetism and Magnetic Effects of Current", [
            "Earth's magnetism", "bar magnet and magnetic dipole moment", "torque on a magnetic dipole",
            "tangent law and tangent galvanometer", "diamagnetic, paramagnetic and ferromagnetic materials", "hysteresis",
            "Biot-Savart law", "magnetic field of a circular coil", "Ampère's circuital law, solenoid and toroid",
            "Lorentz force and motion of charges in a magnetic field", "cyclotron",
            "force between parallel conductors", "torque on a current loop and moving coil galvanometer"]),
        ("Electromagnetic Induction and Alternating Current", [
            "Faraday's laws and Lenz's law", "motional emf", "eddy currents", "self and mutual induction",
            "AC generator", "transformer", "rms value of alternating current", "AC circuits with R, L and C",
            "series RLC circuit and resonance", "power in AC circuits and power factor", "LC oscillations"]),
        ("Electromagnetic Waves", [
            "displacement current", "Maxwell's equations (qualitative)", "properties of electromagnetic waves",
            "electromagnetic spectrum", "emission and absorption spectra", "Fraunhofer lines"]),
        ("Ray Optics", [
            "spherical mirrors and the mirror equation", "speed of light", "refraction and Snell's law",
            "total internal reflection and its applications", "refraction at a spherical surface",
            "lens maker's formula", "thin lens formula and power of a lens", "combination of lenses",
            "prism and dispersion", "scattering of light"]),
        ("Wave Optics", [
            "Huygens' principle", "interference and Young's double slit experiment", "interference in thin films",
            "diffraction at a single slit", "diffraction grating", "resolving power", "polarisation",
            "Brewster's law and Malus' law", "microscope and telescope"]),
        ("Dual Nature of Radiation and Matter", [
            "photoelectric effect", "Einstein's photoelectric equation", "photo cells", "de Broglie wavelength",
            "Davisson-Germer experiment", "electron microscope", "X-rays"]),
        ("Atomic and Nuclear Physics", [
            "discharge tubes and cathode rays", "Thomson's e/m experiment", "Millikan's oil drop experiment",
            "Rutherford's atom model", "Bohr model of the hydrogen atom", "energy levels and spectral series",
            "nuclear size, density, mass defect and binding energy", "radioactivity and the law of radioactive decay",
            "half-life and mean life", "nuclear fission and fusion", "nuclear reactor", "elementary particles"]),
        ("Electronics and Communication", [
            "intrinsic and extrinsic semiconductors", "PN junction diode and rectifiers", "Zener diode",
            "LED, photodiode and solar cell", "bipolar junction transistor and amplifier", "transistor as a switch and oscillator",
            "logic gates and Boolean algebra", "De Morgan's theorems", "amplitude, frequency and phase modulation",
            "elements of a communication system", "satellite and fibre optic communication"]),
        ("Recent Developments in Physics", [
            "nanoscience and nanotechnology", "robotics", "physics in medical diagnosis and therapy",
            "particle physics", "cosmology", "gravitational waves"]),
    ),
    ("tn", 12, "chemistry"): _units(
        ("Metallurgy", [
            "occurrence of metals", "concentration of ores", "extraction of crude metal",
            "thermodynamic principles and Ellingham diagram", "electrochemical principles of metallurgy",
            "refining of crude metals", "applications of aluminium, zinc, iron, copper and gold"]),
        ("p-Block Elements - I", [
            "general trends in p-block elements", "inert pair effect", "boron, borax and boric acid", "diborane",
            "aluminium chloride and alums", "allotropes of carbon", "carbon monoxide and carbon dioxide",
            "silicon tetrachloride, silicones, silicates and zeolites"]),
        ("p-Block Elements - II", [
            "nitrogen, ammonia and nitric acid", "oxides of nitrogen", "phosphorus, phosphine and phosphorus halides",
            "oxoacids of phosphorus", "oxygen and ozone", "sulphur dioxide and sulphuric acid",
            "chlorine and hydrogen chloride", "interhalogen compounds and oxoacids of halogens", "noble gases and their compounds"]),
        ("Transition and Inner Transition Elements", [
            "electronic configuration of d-block elements", "atomic radius, ionisation energy and oxidation states",
            "magnetic properties, colour and catalytic properties", "alloys and interstitial compounds",
            "potassium dichromate", "potassium permanganate", "lanthanoids and lanthanoid contraction", "actinoids"]),
        ("Coordination Chemistry", [
            "Werner's theory", "ligands, coordination number and chelates", "IUPAC nomenclature of coordination compounds",
            "isomerism in coordination compounds", "valence bond theory", "crystal field theory",
            "colour and magnetic properties of complexes", "stability and applications of complexes"]),
        ("Solid State", [
            "crystalline and amorphous solids", "unit cell and crystal lattices", "simple, body-centered and face-centered cubic cells",
            "packing in solids and packing efficiency", "density of a unit cell", "Schottky and Frenkel defects",
            "metal excess and metal deficiency defects"]),
        ("Chemical Kinetics", [
            "rate of a reaction and rate law", "order and molecularity", "integrated rate equations for zero and first order",
            "half-life", "pseudo first order reactions", "collision theory", "Arrhenius equation and activation energy",
            "factors affecting the rate of reaction"]),
        ("Ionic Equilibrium", [
            "Arrhenius, Lowry-Brønsted and Lewis concepts of acids and bases", "strength of acids and bases",
            "ionisation of water and pH", "Ostwald's dilution law", "common ion effect",
            "buffer solutions and Henderson equation", "salt hydrolysis", "solubility product"]),
        ("Electro Chemistry", [
            "conductance and conductivity", "molar conductivity", "Kohlrausch's law", "electrochemical cells",
            "electrode potential and emf", "Nernst equation", "emf and Gibbs free energy",
            "electrolysis and Faraday's laws", "batteries and fuel cells", "corrosion"]),
        ("Surface Chemistry", [
            "physisorption and chemisorption", "Freundlich adsorption isotherm", "catalysis and its theories",
            "enzyme catalysis", "classification and preparation of colloids",
            "Tyndall effect, Brownian motion, electrophoresis and coagulation", "emulsions"]),
        ("Hydroxy Compounds and Ethers", [
            "classification and nomenclature of alcohols", "preparation of alcohols", "properties of alcohols",
            "tests to distinguish primary, secondary and tertiary alcohols", "phenols: preparation and properties",
            "ethers: preparation and properties"]),
        ("Carbonyl Compounds and Carboxylic Acids", [
            "nomenclature of aldehydes and ketones", "preparation of aldehydes and ketones", "nucleophilic addition reactions",
            "aldol condensation and Cannizzaro reaction", "Tollens' and Fehling's tests",
            "carboxylic acids: preparation and properties", "acidity of carboxylic acids", "derivatives of carboxylic acids"]),
        ("Organic Nitrogen Compounds", [
            "nitro compounds", "classification and nomenclature of amines", "preparation of amines",
            "basic character of amines", "carbylamine reaction and tests for amines", "diazonium salts and their reactions",
            "cyanides and isocyanides"]),
        ("Biomolecules", [
            "carbohydrates: glucose, fructose, sucrose, starch, cellulose", "amino acids and proteins",
            "structure of proteins and denaturation", "enzymes", "lipids", "vitamins", "nucleic acids: DNA and RNA", "hormones"]),
        ("Chemistry in Everyday Life", [
            "drugs and their classification", "drug-target interaction",
            "antacids, antihistamines, analgesics, antimicrobials and antiseptics",
            "food additives: preservatives, sweeteners and antioxidants", "soaps and detergents",
            "polymers and polymerisation", "nylon, Bakelite and rubber", "biodegradable polymers"]),
    ),
    # ---------------------------------------------------------------- NCERT, Class 11
    ("ncert", 11, "maths"): _units(
        ("Sets", [
            "sets and their representations", "empty, finite and infinite sets", "subsets and intervals",
            "power set and universal set", "Venn diagrams", "union, intersection, difference and complement of sets"]),
        ("Relations and Functions", [
            "cartesian product of sets", "relations", "functions, domain and range",
            "real valued functions and their graphs", "algebra of real functions"]),
        ("Trigonometric Functions", [
            "angles in degrees and radians", "trigonometric functions of any angle", "signs and graphs of trigonometric functions",
            "trigonometric functions of sum and difference of two angles", "multiple angle formulas",
            "sum-to-product and product-to-sum formulas"]),
        ("Complex Numbers and Quadratic Equations", [
            "complex numbers and their algebra", "modulus and conjugate", "Argand plane and polar representation",
            "quadratic equations with complex roots"]),
        ("Linear Inequalities", [
            "inequalities", "algebraic solutions of linear inequalities in one variable",
            "graphical representation on the number line"]),
        ("Permutations and Combinations", [
            "fundamental principle of counting", "factorial notation", "permutations",
            "permutations when objects are not all distinct", "combinations"]),
        ("Binomial Theorem", [
            "binomial theorem for positive integral indices", "Pascal's triangle",
            "using the binomial theorem for approximations and comparisons"]),
        ("Sequences and Series", [
            "sequences and series", "geometric progression", "sum to n terms of a GP",
            "relationship between arithmetic mean and geometric mean"]),
        ("Straight Lines", [
            "slope of a line", "angle between two lines and collinearity", "various forms of the equation of a line",
            "distance of a point from a line", "distance between two parallel lines"]),
        ("Conic Sections", [
            "sections of a cone", "circle", "parabola", "ellipse", "hyperbola",
            "foci, eccentricity and latus rectum"]),
        ("Introduction to Three Dimensional Geometry", [
            "coordinate axes and coordinate planes in three dimensions", "coordinates of a point in space",
            "distance between two points"]),
        ("Limits and Derivatives", [
            "intuitive idea of derivatives", "limits", "limits of polynomials and rational functions",
            "limits of trigonometric functions", "derivative from first principles", "algebra of derivatives"]),
        ("Statistics", [
            "measures of dispersion", "range", "mean deviation", "variance and standard deviation of ungrouped data",
            "variance and standard deviation of grouped data"]),
        ("Probability", [
            "random experiments and sample space", "events and types of events", "axiomatic approach to probability",
            "probability of 'not', 'and' and 'or' events"]),
    ),
    ("ncert", 11, "physics"): _units(
        ("Units and Measurements", [
            "the international system of units", "significant figures", "dimensions of physical quantities",
            "dimensional formulae and equations", "dimensional analysis and its applications"]),
        ("Motion in a Straight Line", [
            "position, path length and displacement", "average velocity and average speed", "instantaneous velocity and speed",
            "acceleration", "kinematic equations for uniformly accelerated motion", "position-time and velocity-time graphs"]),
        ("Motion in a Plane", [
            "scalars and vectors", "addition and subtraction of vectors (graphical method)", "resolution of vectors",
            "vector addition (analytical method)", "motion in a plane with constant acceleration", "projectile motion",
            "uniform circular motion"]),
        ("Laws of Motion", [
            "Newton's first, second and third laws", "momentum and impulse", "conservation of momentum",
            "equilibrium of a particle", "friction", "circular motion and banking of roads",
            "solving problems with free-body diagrams"]),
        ("Work, Energy and Power", [
            "work and kinetic energy: the work-energy theorem", "work done by a variable force", "potential energy of a spring",
            "conservation of mechanical energy", "power", "collisions in one and two dimensions"]),
        ("System of Particles and Rotational Motion", [
            "centre of mass", "motion of the centre of mass", "vector product of two vectors",
            "angular velocity and angular acceleration", "torque and angular momentum", "equilibrium of a rigid body",
            "moment of inertia", "dynamics of rotation about a fixed axis", "angular momentum in fixed axis rotation"]),
        ("Gravitation", [
            "Kepler's laws", "universal law of gravitation", "acceleration due to gravity and its variation with height and depth",
            "gravitational potential energy", "escape speed", "earth satellites", "energy of an orbiting satellite"]),
        ("Mechanical Properties of Solids", [
            "stress and strain", "Hooke's law", "stress-strain curve", "Young's modulus",
            "shear modulus and bulk modulus", "applications of elastic behaviour"]),
        ("Mechanical Properties of Fluids", [
            "pressure and Pascal's law", "variation of pressure with depth", "atmospheric and gauge pressure",
            "hydraulic machines", "streamline flow and the equation of continuity", "Bernoulli's principle",
            "viscosity, Stokes' law and terminal velocity", "surface tension, angle of contact and capillary rise"]),
        ("Thermal Properties of Matter", [
            "temperature and heat", "ideal gas equation and absolute temperature", "thermal expansion",
            "specific heat capacity and calorimetry", "change of state and latent heat",
            "conduction, convection and radiation", "Newton's law of cooling"]),
        ("Thermodynamics", [
            "thermal equilibrium and the zeroth law", "heat, internal energy and work", "first law of thermodynamics",
            "thermodynamic state variables", "thermodynamic processes", "second law of thermodynamics",
            "reversible and irreversible processes", "Carnot engine"]),
        ("Kinetic Theory", [
            "molecular nature of matter", "behaviour of gases", "pressure of an ideal gas",
            "kinetic interpretation of temperature", "law of equipartition of energy",
            "specific heat capacity of gases", "mean free path"]),
        ("Oscillations", [
            "periodic and oscillatory motion", "simple harmonic motion", "SHM and uniform circular motion",
            "velocity and acceleration in SHM", "force law for SHM", "energy in SHM", "simple pendulum"]),
        ("Waves", [
            "transverse and longitudinal waves", "displacement relation in a progressive wave", "speed of a travelling wave",
            "principle of superposition", "reflection of waves", "standing waves in strings and pipes", "beats"]),
    ),
    ("ncert", 11, "chemistry"): _units(
        ("Some Basic Concepts of Chemistry", [
            "nature of matter", "properties of matter and their measurement", "significant figures",
            "laws of chemical combination", "Dalton's atomic theory", "atomic and molecular masses",
            "mole concept and molar mass", "percentage composition", "empirical and molecular formulae",
            "stoichiometry and limiting reagent", "molarity, molality and mole fraction"]),
        ("Structure of Atom", [
            "discovery of sub-atomic particles", "Thomson and Rutherford models", "atomic number, isotopes and isobars",
            "electromagnetic radiation", "Planck's quantum theory and photoelectric effect",
            "line spectrum of hydrogen and Bohr's model", "dual behaviour of matter and de Broglie relation",
            "Heisenberg's uncertainty principle", "quantum numbers", "shapes of atomic orbitals",
            "Aufbau principle, Pauli exclusion principle and Hund's rule", "electronic configuration and stability"]),
        ("Classification of Elements and Periodicity in Properties", [
            "genesis of periodic classification", "modern periodic law", "names of elements with atomic number above 100",
            "s, p, d and f blocks", "atomic and ionic radii", "ionization enthalpy", "electron gain enthalpy",
            "electronegativity", "periodic trends in chemical properties"]),
        ("Chemical Bonding and Molecular Structure", [
            "Kossel-Lewis approach and octet rule", "formal charge", "ionic bond and lattice enthalpy",
            "bond parameters", "resonance", "polarity of bonds and dipole moment", "VSEPR theory",
            "valence bond theory", "hybridisation", "molecular orbital theory of homonuclear diatomic molecules",
            "hydrogen bonding"]),
        ("Thermodynamics", [
            "system, surroundings and state functions", "first law and internal energy", "work and heat", "enthalpy",
            "measurement of ΔU and ΔH (calorimetry)", "enthalpy change of a reaction", "Hess's law",
            "enthalpies of formation, combustion, atomisation and bond dissociation", "spontaneity and entropy",
            "Gibbs energy and equilibrium"]),
        ("Equilibrium", [
            "equilibrium in physical processes", "law of chemical equilibrium and equilibrium constant",
            "Kp and Kc", "homogeneous and heterogeneous equilibria", "applications of the equilibrium constant",
            "Le Chatelier's principle", "Arrhenius, Brønsted-Lowry and Lewis acids and bases",
            "ionisation of water and pH", "ionisation constants of weak acids and bases", "common ion effect",
            "hydrolysis of salts", "buffer solutions", "solubility product"]),
        ("Redox Reactions", [
            "classical idea of redox reactions", "redox reactions as electron transfer", "oxidation number",
            "types of redox reactions", "balancing redox reactions (oxidation number and half-reaction methods)",
            "redox reactions and electrode processes"]),
        ("Organic Chemistry - Some Basic Principles and Techniques", [
            "tetravalence and hybridisation of carbon", "structural representations of organic compounds",
            "classification of organic compounds", "IUPAC nomenclature", "isomerism",
            "bond cleavage, electrophiles and nucleophiles", "inductive, resonance, electromeric effects and hyperconjugation",
            "methods of purification", "qualitative analysis (Lassaigne's test)", "quantitative analysis"]),
        ("Hydrocarbons", [
            "classification of hydrocarbons", "alkanes: preparation, properties and conformations",
            "alkenes: isomerism, preparation and properties", "Markovnikov's rule and peroxide effect",
            "alkynes: preparation, properties and acidic character", "benzene: structure and aromaticity",
            "electrophilic substitution and directive influence", "carcinogenicity and toxicity"]),
    ),
    # ---------------------------------------------------------------- NCERT, Class 12
    ("ncert", 12, "maths"): _units(
        ("Relations and Functions", [
            "types of relations: reflexive, symmetric, transitive, equivalence", "types of functions: one-one and onto",
            "composition of functions and invertible functions"]),
        ("Inverse Trigonometric Functions", [
            "domain, range and principal value branches", "graphs of inverse trigonometric functions",
            "elementary properties of inverse trigonometric functions"]),
        ("Matrices", [
            "types of matrices", "operations on matrices", "transpose of a matrix",
            "symmetric and skew-symmetric matrices", "invertible matrices"]),
        ("Determinants", [
            "determinant of a square matrix up to order 3", "area of a triangle", "minors and cofactors",
            "adjoint and inverse of a matrix", "solving a system of linear equations using the inverse of a matrix"]),
        ("Continuity and Differentiability", [
            "continuity", "algebra of continuous functions", "differentiability and the chain rule",
            "derivatives of inverse trigonometric functions", "derivatives of implicit functions",
            "exponential and logarithmic functions", "logarithmic differentiation", "derivatives of functions in parametric form",
            "second order derivatives"]),
        ("Application of Derivatives", [
            "rate of change of quantities", "increasing and decreasing functions", "maxima and minima",
            "first and second derivative tests", "absolute maxima and minima"]),
        ("Integrals", [
            "integration as the inverse of differentiation", "integration by substitution", "integration using partial fractions",
            "integration by parts", "integrals of some particular functions", "definite integrals",
            "fundamental theorem of calculus", "evaluating definite integrals by substitution", "properties of definite integrals"]),
        ("Application of Integrals", [
            "area under simple curves", "areas of circles, parabolas and ellipses"]),
        ("Differential Equations", [
            "order and degree", "general and particular solutions", "variables separable method",
            "homogeneous differential equations", "linear differential equations"]),
        ("Vector Algebra", [
            "vectors and scalars", "types of vectors", "addition of vectors and multiplication by a scalar",
            "components of a vector", "section formula", "scalar (dot) product and projection", "vector (cross) product"]),
        ("Three Dimensional Geometry", [
            "direction cosines and direction ratios", "equation of a line in space", "angle between two lines",
            "shortest distance between two lines"]),
        ("Linear Programming", [
            "linear programming problems and their formulation", "graphical method of solution",
            "feasible and infeasible regions", "optimal solution"]),
        ("Probability", [
            "conditional probability", "multiplication theorem on probability", "independent events",
            "total probability and Bayes' theorem"]),
    ),
    ("ncert", 12, "physics"): _units(
        ("Electric Charges and Fields", [
            "electric charge and its properties", "conductors and insulators", "Coulomb's law",
            "forces between multiple charges", "electric field and field lines", "electric flux",
            "electric dipole and dipole in a uniform field", "continuous charge distribution",
            "Gauss's law and its applications"]),
        ("Electrostatic Potential and Capacitance", [
            "electrostatic potential", "potential due to a point charge, a dipole and a system of charges",
            "equipotential surfaces", "potential energy of a system of charges", "electrostatics of conductors",
            "dielectrics and polarisation", "capacitors and capacitance", "parallel plate capacitor and the effect of a dielectric",
            "combination of capacitors", "energy stored in a capacitor"]),
        ("Current Electricity", [
            "electric current and drift velocity", "Ohm's law and mobility", "limitations of Ohm's law",
            "resistivity and its temperature dependence", "electrical energy and power", "emf and internal resistance",
            "cells in series and parallel", "Kirchhoff's rules", "Wheatstone bridge"]),
        ("Moving Charges and Magnetism", [
            "magnetic force and Lorentz force", "motion of a charge in a magnetic field", "Biot-Savart law",
            "magnetic field on the axis of a circular loop", "Ampère's circuital law", "the solenoid",
            "force between two parallel currents and the ampere", "torque on a current loop and magnetic dipole",
            "moving coil galvanometer"]),
        ("Magnetism and Matter", [
            "the bar magnet", "magnetic field lines", "magnetism and Gauss's law", "magnetisation and magnetic intensity",
            "diamagnetism, paramagnetism and ferromagnetism"]),
        ("Electromagnetic Induction", [
            "experiments of Faraday and Henry", "magnetic flux", "Faraday's law of induction",
            "Lenz's law and conservation of energy", "motional emf", "self and mutual inductance", "AC generator"]),
        ("Alternating Current", [
            "AC voltage applied to a resistor", "phasors", "AC voltage applied to an inductor and a capacitor",
            "series LCR circuit and resonance", "power in an AC circuit and power factor", "transformers"]),
        ("Electromagnetic Waves", [
            "displacement current", "electromagnetic waves and their sources", "nature of electromagnetic waves",
            "electromagnetic spectrum"]),
        ("Ray Optics and Optical Instruments", [
            "reflection by spherical mirrors", "refraction", "total internal reflection",
            "refraction at spherical surfaces and by lenses", "lens maker's formula", "power of a lens and combination of lenses",
            "refraction through a prism", "microscope and telescope"]),
        ("Wave Optics", [
            "Huygens' principle", "reflection and refraction using Huygens' principle",
            "coherent and incoherent addition of waves", "interference and Young's double slit experiment",
            "diffraction at a single slit", "polarisation"]),
        ("Dual Nature of Radiation and Matter", [
            "electron emission", "photoelectric effect and its experimental study", "failure of the wave theory of light",
            "Einstein's photoelectric equation", "particle nature of light: the photon", "wave nature of matter: de Broglie wavelength"]),
        ("Atoms", [
            "alpha-particle scattering and Rutherford's nuclear model", "atomic spectra", "Bohr model of the hydrogen atom",
            "energy levels", "line spectra of the hydrogen atom", "de Broglie's explanation of Bohr's second postulate"]),
        ("Nuclei", [
            "atomic masses and composition of the nucleus", "size of the nucleus", "mass-energy relation and mass defect",
            "nuclear binding energy and binding energy per nucleon", "nuclear force", "nuclear fission and fusion"]),
        ("Semiconductor Electronics: Materials, Devices and Simple Circuits", [
            "metals, conductors and semiconductors (energy bands)", "intrinsic semiconductors", "extrinsic semiconductors",
            "p-n junction", "semiconductor diode", "diode as a rectifier"]),
    ),
    ("ncert", 12, "chemistry"): _units(
        ("Solutions", [
            "types of solutions", "expressing concentration: mass percentage, mole fraction, molarity, molality, ppm",
            "solubility of gases and Henry's law", "vapour pressure and Raoult's law", "ideal and non-ideal solutions",
            "relative lowering of vapour pressure", "elevation of boiling point and depression of freezing point",
            "osmotic pressure", "abnormal molar masses and van't Hoff factor"]),
        ("Electrochemistry", [
            "electrochemical and galvanic cells", "electrode potential and the standard hydrogen electrode", "Nernst equation",
            "emf of a cell and Gibbs energy", "conductance of electrolytic solutions",
            "molar conductivity and its variation with concentration", "Kohlrausch's law", "electrolytic cells and Faraday's laws",
            "products of electrolysis", "batteries and fuel cells", "corrosion"]),
        ("Chemical Kinetics", [
            "rate of a chemical reaction", "factors affecting the rate", "rate law and rate constant",
            "order and molecularity", "integrated rate equations for zero and first order reactions", "half-life",
            "pseudo first order reactions", "temperature dependence and the Arrhenius equation", "effect of a catalyst",
            "collision theory"]),
        ("The d- and f-Block Elements", [
            "position and electronic configuration of d-block elements", "atomic radii, ionisation enthalpies and oxidation states",
            "magnetic properties and colour", "catalytic properties, complexes, interstitial compounds and alloys",
            "potassium dichromate and potassium permanganate", "lanthanoids and lanthanoid contraction", "actinoids",
            "applications of d- and f-block elements"]),
        ("Coordination Compounds", [
            "Werner's theory", "definitions of terms used in coordination compounds", "nomenclature of coordination compounds",
            "isomerism in coordination compounds", "valence bond theory", "crystal field theory",
            "colour and magnetic properties", "bonding in metal carbonyls", "importance and applications"]),
        ("Haloalkanes and Haloarenes", [
            "classification and nomenclature", "nature of the C-X bond", "methods of preparation", "physical properties",
            "nucleophilic substitution: SN1 and SN2", "optical activity, chirality and racemisation", "elimination reactions",
            "reactions with metals: Grignard and Wurtz reactions", "reactions of haloarenes", "polyhalogen compounds"]),
        ("Alcohols, Phenols and Ethers", [
            "classification and nomenclature", "preparation of alcohols", "preparation of phenols",
            "physical properties", "chemical reactions of alcohols", "acidity and reactions of phenols",
            "some commercially important alcohols", "ethers: preparation, properties and reactions"]),
        ("Aldehydes, Ketones and Carboxylic Acids", [
            "nomenclature and structure of the carbonyl group", "preparation of aldehydes and ketones",
            "nucleophilic addition reactions", "reduction and oxidation; Tollens' and Fehling's tests",
            "aldol condensation and Cannizzaro reaction", "preparation of carboxylic acids", "acidity of carboxylic acids",
            "chemical reactions and uses of carboxylic acids"]),
        ("Amines", [
            "structure, classification and nomenclature", "preparation of amines", "basic character of amines and pKb",
            "alkylation, acylation, carbylamine reaction and Hinsberg's test", "diazonium salts: preparation and properties",
            "importance of diazonium salts in synthesis"]),
        ("Biomolecules", [
            "classification of carbohydrates", "glucose and fructose", "disaccharides and polysaccharides",
            "amino acids and the peptide bond", "structure and denaturation of proteins", "enzymes", "vitamins",
            "nucleic acids: DNA and RNA", "hormones"]),
    ),
}


def courses() -> list[tuple[str, int, str]]:
    """Every (board, standard, subject) Aasaan covers."""
    return [(board, standard, subject) for board in BOARDS for standard in STANDARDS for subject in COURSES[standard]]


def topics(board: str, standard: int, subject: str) -> list[tuple[Unit, str]]:
    """Every (unit, topic) pair for one board, class and subject."""
    return [(unit, topic) for unit in SYLLABUS[(board, standard, subject)] for topic in unit.topics]


def course_name(standard: int, subject: str) -> str:
    """"Class 12 Physics", for prompts."""
    return f"Class {standard} {subject.capitalize()}"
