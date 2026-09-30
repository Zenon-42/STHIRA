sthira/
│
├── app/
│   ├── main.py
│   └── viewer.py
|   ├── geometry.py
│   └── 
| 
│
├── models/
│   └── test.stl
│
└── requirements.txt

## Future Re-factored architecture

app/
├── main.py
├── viewer.py
│
├── geometry/
│   ├── __init__.py
│   ├── mesh_io.py         # load, inspect, watertight, bounds
│   ├── clipping.py        # submerged solid, waterplane slice
│   └── centroid.py        # volume centroid
│
├── hydrostatics/
│   ├── __init__.py
│   ├── volume.py          # volume, displacement
│   ├── waterplane.py      # area, LCF, TCF, BMt, BMl
│   ├── buoyancy.py        # CB, KB, LCB, TCB
│   └── metacentric.py     # KM, (later) GM
│
├── loading/
│   ├── __init__.py
│   ├── condition.py       # mass items, total mass
│   └── gravity.py         # CG, KG, LCG, TCG
│
└── stability/             # (empty for now)
    └── __init__.py

Full hydrostatics state at water level 0.05(ship) & 1.5(box)
=================================================================================================
|   Quantity	                           Box	                                    Ship        |
=================================================================================================
|                                                                                               |
| Submerged volume	                    60.000 m³	                               0.007702 m³  |
| Waterplane area	                    40.000 m²	                               0.191746 m²  |
| KB	                                0.750000 m	                               0.028580 m   |
| LCB	                                0.000000 m	                               0.063338 m   |
| TCB	                                0.000000 m	                               0.000237 m   |
| LCF	                                0.000000 m	                               0.048812 m   |
| BM_t	                                0.888889 m	                               0.064772 m   |
| BM_l	                                5.555556 m      	                       2.295567 m   |
| KM_t	                                1.638889 m	                               0.093352 m   |
| KM_l	                                6.305556 m	                               2.324147 m   |
=================================================================================================