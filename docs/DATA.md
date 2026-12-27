# 数据字典 / Data map

CSV files are UTF-8 with headers. Positions and dimensions use mm, angles degrees, flight times seconds, event volumes mL, and speeds m/s unless noted. Raw launch vectors contain [x, y, z, vx, vy, vz] in mm and mm/s. Tables start at zero. The replay menu starts at one.

| 数据 / Data | Observation and interpretation |
|---|---|
| [confirm_pose](../data/confirm_pose.csv) | 360 posture blocks × four shells × two ejection laws. The same pose ID uses paired input flows across all designs. |
| [confirm](../data/confirm.csv) | Paired posture means and ordinary bootstrap intervals. Reduction = 1 − Arc/base. lo and hi refer to the absolute mean difference Arc − base. lower and higher count postures. Undefined ratios are NA. |
| [stress](../data/arc/stress.csv), [raw stress](../data/arc/stress_pose.csv) | 80 additional poses under extended inputs. Each uses 16 different events with 16 time samples. |
| [incidence](../data/incidence.csv), [relative intervals](../data/relative_intervals.csv) | The incidence sweep uses the same 2× section for both profiles. Relative reduction intervals use the percentile distribution of paired ratios of sample means. |
| [contact map](../data/contacts.csv) | First contacts in the narrow-stance fast panel. The reference height is 1,755 mm. Coordinates show the body from the front. Each 5 × 5 mm bin stores the summed score divided by 180. All projected hits are accumulated, including surfaces that would be occluded from this camera. |
| [confirm_probes](../data/confirm_probes.csv) | 16 postures, eight per stance. Tests 48 directions, 11 redirects, 1 mm secondary drops with air drag, and the Arc assembly with hardware. |
| [runoff](../data/runoff.csv) | Alternate scenario routing all initial outer wall or exterior half-rim contacts to vertical drips from 349.9 mm. This intentionally replaces the affected launch, without adding a second copy of its mass. |
| [Box-E paths](../data/arc/Box-E.json), [Arc paths](../data/arc/Arc.json) | Selected paired fast fan paths. Contact records contain [tag, segment duration, x, y, z, angle]. Flight starts at the previous hit with a 0.01 mm numerical offset. The cutaway exaggerates the tracer width. |
| [bench](../data/arc/bench.csv), [aim](../data/aim.csv), [drips](../data/drips.csv), [interrupted](../data/interrupted.csv) | Controlled nozzle conditions, angular scan, low-speed terminal drips and an interrupted waveform. nan denotes an undefined impact angle, for example at the drain. |
| [regimes](../data/regimes.csv), [drag](../data/drag.csv), [secondary drag](../data/drag_eject.csv) | Dimensionless fluid parameters, independent sphere drag and secondary paths. Diameter 0 disables drag. We_in_plate_range measures the share in the range 340–1,400. |
| [resolution](../data/resolution.csv), [fans](../data/fans.csv) | Mesh density, time sampling and directional probes for single-redirect screening. These are separate from the repeated-contact body study. |
| [geometry](../data/arc/geometry.json), [clearance](../data/arc/assembly_clearance.csv), [forward translation](../data/arc/forward.csv) | Triangle and minimum-distance checks, static assembly-to-body separation and contact counts after rigid translation. |
| [assembly](../data/arc/assembly_audit.json), [interfaces](../data/arc/assembly_pairs.csv), [body](../data/arc/assembly_body.csv) | Assembly pair contacts and separate part-group clearance checks. |
| [rinse](../data/arc/rinse.csv), [rinse droplets](../data/arc/rinse_drops.csv), [loads](../data/arc/loads.csv) | Equal-speed outlet estimates, secondary sphere drag comparison and idealized static beam screening. |
| [FLIP](../data/flip), [wet surfaces](../local), [dry surfaces](../material) | Separate solver diagnostics. f30 and f60 are 120-cell scenes. q96 and q152 are additional resolutions. See each solver for time and metric definitions. |

## Fields

- **Geometry** · [Arc](../src/arc.py) and the three controls use [one parametric shell generator](../src/shape.py). Lip is a crest height. Lean is the rear horizontal displacement per unit height. Knee and stop are transition centers. Extension translates the shell. Reach adjusts the front tangent without moving the drain. Crown and skew describe the leading edge.
- **Nozzle** · moving 0 = fixed elliptical area, 1 = variable area. Depth is the y coordinate. Rise and fall are fractions of the duration. Phase is in radians. Split 1 = two branches.
- **Recipients** · Tags 0 = no intersection, 1 = wall, 2 = basin, 3 = bottom blend, 4 = rim, 5 = drain, 6 = exterior, 10 = shoe, 11 = shin, 12 = upper trousers and pelvis, 13 = torso and sleeves, 14 = hand, 15 = head and neck, 20 = floor, 21 = rear wall, 22 = fittings. Garment = shin + trousers + jacket. Each path terminates on first body contact.
- **Repeated contacts** · fast selects the launch law. The default later weight is 0.35. g0 through g5 partition the contact index by number of redirects. via_floor, body_through_rim and via_shoulder are subsets and cannot be added to the total. retained_upper is the upper bound on the remaining weighted paths. any_direction counts directional access without angular weights or attenuation. constant retains the attenuation and assigns a first-impact weight of one. sin2 uses the normal energy fraction. no_floor excludes paths involving the floor.
- **Travel outside** · outside_direct counts primary impacts on exterior surfaces, floor, rear wall, human, hardware or a miss. The rolled lip counts as a rim in this main convention. out_secondary weights paths from a captured initial impact that later touch an outside surface, including a person. Outward travel from different liquid packets is sampled rather than measured. The alternative runoff study reclassifies the outside half of the rolled lip.
- **Other diagnostic tables** · cut25 through cut45 count the incident liquid share above each angle. energy is J/kg. source is the angular surrogate. front and escape are its product with fractions of directions reaching the front gate or escaping the body-free bowl. They are not predicted splash masses.

[中文方法](METHODS.md) · [Methods in English](METHODS.en.md)
