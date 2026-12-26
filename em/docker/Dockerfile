# ihp-ems: openEMS with its Python modules. Build: docker build -t ihp-ems em/docker
# Merged from the three layers the extraction was run with; this single file itself has not been rebuilt.
FROM debian:trixie-slim
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates python3-numpy python3-scipy python3-matplotlib python3-pip
RUN apt-get update && apt-get install -y --no-install-recommends git build-essential cmake libhdf5-dev libvtk9-dev libboost-all-dev libcgal-dev libtinyxml-dev libgmp-dev libmpfr-dev cython3 python3-dev python3-setuptools python3-setuptools-scm python3-h5py python3-wheel
RUN git clone --recursive --depth 1 --shallow-submodules https://github.com/thliebig/openEMS-Project.git /src/oe
RUN cd /src/oe && for p in fparser CSXCAD openEMS; do mkdir -p $p/b && (cd $p/b && cmake .. -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/opt/oe -DFPARSER_ROOT_DIR=/opt/oe -DCSXCAD_ROOT_DIR=/opt/oe -DWITH_MPI=0 && make -j6 && make install) || exit 1; done
RUN export CSXCAD_INSTALL_PATH=/opt/oe OPENEMS_INSTALL_PATH=/opt/oe SETUPTOOLS_SCM_PRETEND_VERSION=0.0.37; cd /src/oe/CSXCAD/python && pip3 install --break-system-packages --no-build-isolation --no-deps . && cd /src/oe/openEMS/python && pip3 install --break-system-packages --no-build-isolation --no-deps .
RUN cd /tmp && python3 -c "import CSXCAD, openEMS; print('ok')"
