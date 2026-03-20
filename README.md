# Designing an intrinsic gain stage with capacitive feedback
## Abstract 
Provides the design of an intrinsic gain stage (IGS) with capacitive feedback according to the gm/ID-methodology. It gives the schematic of the design, optimization approach, comparison discussion and several plots.
## Files
Project_IGS/
├── README.md
├── .gitignore                  
├── list_of_materials.svg   // All materials needed for prototype
├── Analysis/               // Theoretical derivations or tests (usually graph outputs)
├── Designs3D/              
│   ├── Flexible_pillars.stl    // Pillar design for printing
│   └── Lid_design.stl          // Lid design for printing
├── Drawings2D/             // CAD drawings of the entire system
│   ├── Design-*.svg            // Images of the drawings
│   └── Design.dxf              // CAD design
├── Firmware/               // Code to flash to the microcontroller
│   ├── *.bat                   // Some bat scripts for help with flashing
│   ├── Main/                       // The actual code
│   └── Build/                      // Compiled code (local)
├── PCB/                    // Circuit schematics and PCB
│   ├── NMJ_scalable_system.kicad_pro // Main project file
|   ├── NMJ_scalable_system.kicad_dru // Design rules
|   ├── NMJ_scalable_system.kicad_pcb // PCB files
|   ├── *.kicad_sch                   // Schematics of different parts of the circuit
|   ├── AllParts.*                    // Symbols, footprints and 3D designs of used components
│   └── ...                              
├── Report/                 
└── SerialCode/             
    ├── *.py                // Code for reading out and processing measurements
    ├── Programs                // Programs with instructions for measurements
    └── DataFromPrograms