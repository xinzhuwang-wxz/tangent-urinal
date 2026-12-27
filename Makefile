CXX ?= c++
CXXFLAGS ?= -O3 -Wall -Wextra -std=c++17
PYTHON ?= python3

.PHONY: all test check geometry local-smoke local-full material-smoke material-full study probes assets
all: test
build/trace: src/trace.cpp
	mkdir -p build
	$(CXX) $(CXXFLAGS) $< -o $@
build/trace_strict: src/trace.cpp
	mkdir -p build
	$(CXX) -O1 -ffp-contract=off -std=c++17 $< -o $@
build/paths: src/paths.cpp src/trace.cpp
	mkdir -p build
	$(CXX) $(CXXFLAGS) $< -o $@
build/paths12: src/paths.cpp src/trace.cpp
	mkdir -p build
	$(CXX) $(CXXFLAGS) -DMAX_CONTACTS=12 $< -o $@
build/geometry_audit: src/geometry_audit.cpp
	mkdir -p build
	$(CXX) $(CXXFLAGS) $< -o $@

check:
	$(PYTHON) local/run.py --check
	$(PYTHON) local/series.py --check
	$(PYTHON) material/run.py --check
	$(PYTHON) tests/check_files.py
	$(PYTHON) tests/test_arc.py

test: build/trace build/trace_strict build/paths build/geometry_audit check
	$(PYTHON) src/geometry_audit.py --arc --float32
	$(PYTHON) src/assembly_audit.py --arc
	$(PYTHON) src/arc_section.py
	$(PYTHON) src/arc_clearance.py
	$(PYTHON) tests/trajectories.py
	$(PYTHON) tests/check_diagnostics.py
	$(PYTHON) tests/check_plots.py

local-smoke:
	$(PYTHON) local/run.py --smoke
material-smoke:
	$(PYTHON) material/run.py --smoke
local-full:
	$(PYTHON) local/run.py --jobs 2
	$(PYTHON) local/series.py --jobs 2
material-full:
	$(PYTHON) material/run.py --jobs 2

study: build/trace build/paths
	mkdir -p data/arc
	$(PYTHON) src/locked.py
	$(PYTHON) src/arc_stress.py
	$(PYTHON) src/replay.py

probes: build/trace build/paths build/paths12
	$(PYTHON) src/verify_gate.py
	$(PYTHON) src/runoff.py
	$(PYTHON) src/use.py
	$(PYTHON) src/validate.py
	$(PYTHON) src/probes.py

geometry: build/trace build/geometry_audit
	mkdir -p data/arc
	$(PYTHON) src/arc_build.py
	$(PYTHON) src/arc_section.py --out data/arc
	$(PYTHON) src/arc_rear_check.py --out data/arc
	$(PYTHON) src/arc_clearance.py --out data/arc

assets: build/trace fields
	$(PYTHON) src/export.py
	$(PYTHON) src/figures.py
	$(PYTHON) src/drawings.py
	$(PYTHON) src/language.py

.PHONY: fields
build/snapshot: local/snapshot.cpp local/impact.cpp
	mkdir -p build
	$(CXX) $(CXXFLAGS) $< -o $@
fields: build/snapshot
	mkdir -p build/fields
	build/snapshot 60 build/fields/60.bin
	build/snapshot 30 build/fields/30.bin
