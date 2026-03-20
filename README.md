# Designing an intrinsic gain stage with capacitive feedback
## Abstract 
Provides the design of an intrinsic gain stage (IGS) with capacitive feedback according to the gm/ID-methodology. It gives the schematic of the design, optimization approach, comparison discussion and several plots.
## Requirements 
- Matlab 
- LTSpice
- Python (see file for packages)
- LaTeX
- LTSpice in path 
## Files
```c
Project_IGS/
├── README.md
├── .gitignore                  
├── runner.py               // Runs LTSPice circuit with variable parameters and returns graphs with specifications
├── Main.tex                // Preamble of the documentation
├── stfloats.sty            // MikTeX had an issue with stfloats.sty package and therefore does not provide it natively
├── Main/                   // Contains all latex files              
│   ├── Body.tex                // Main part of the documentation
│   └── ...                     // TikZ figures and tables
└── Code/                   // Contains most of the code
    ├── 180nch.mat,180pnch.mat  // Lookup table data
    ├── look_up.m               // Function to read lookup table data 
    ├── optimization.m          // Code implementing the gm/ID method
    ├── ieee_style_matlab.m     // Formatting of graphs 
    ├── *.pdf                   // Graphs resulting from the optimization of variables using optimization.m
    ├── et4252_hspice.sp        // MOSFET model 
    ├── Circuit.asc             // LTSpice circuit
    └── Circuit_*.pdf           // Graphs resulting from the output of the LTSPICE simulation
```