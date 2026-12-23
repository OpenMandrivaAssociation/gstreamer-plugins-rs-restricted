%define _name gst-plugins-rs
%define gst_branch 1.0
# Disable csound for now, bring issue upstream
#%%global __requires_exclude pkgconfig\\(csound\\)

##########################
# Hardcode PLF build
%define build_plf 1
##########################

%if %{build_plf}
%define distsuffix plf
# make EVR of plf build higher than regular to allow update
%define extrarelsuffix plf
%define build_vvdec 1
%endif

Name:           gstreamer-plugins-rs
Version:        1.28.10
# Make sure that release in restriected is higher than in main
Release:        101
Summary:        GStreamer Streaming-Media Framework Plug-Ins
License:        LGPL-2.1-or-later
Group:          Productivity/Multimedia/Other
URL:            https://gitlab.freedesktop.org/gstreamer/gst-plugins-rs
Source0:        https://gitlab.freedesktop.org/gstreamer/gst-plugins-rs/-/archive/gstreamer-%{version}/gst-plugins-rs-gstreamer-%{version}.tar.bz2
Source2:        vendor.tar.xz
#Source3:        cargo_config
Source4:        gstreamer-plugins-rs.appdata.xml

BuildRequires:	rust
BuildRequires:	cargo
BuildRequires:  cargo-c
BuildRequires:  rust-packaging
BuildRequires:  clang
# Disable csound for now, bring issue upstream
#BuildRequires:  csound-devel
BuildRequires:  llvm
BuildRequires:  git
BuildRequires:	make
BuildRequires:  meson >= 0.60
BuildRequires:  nasm
BuildRequires:  pkgconfig
BuildRequires:  python3dist(tomli)
BuildRequires:  zstd
BuildRequires:  pkgconfig(cairo) >= 1.10.0
BuildRequires:  pkgconfig(dav1d)
BuildRequires:  pkgconfig(gstreamer-1.0)
BuildRequires:  pkgconfig(gstreamer-base-1.0)
BuildRequires:  pkgconfig(gstreamer-plugins-base-1.0)
BuildRequires:  pkgconfig(gstreamer-webrtc-1.0)
BuildRequires:	pkgconfig(gstreamer-validate-1.0)
BuildRequires:  pkgconfig(gtk4)
BuildRequires:  pkgconfig(libsodium)
BuildRequires:  pkgconfig(libwebp)
BuildRequires:  pkgconfig(openssl)
BuildRequires:  pkgconfig(pango)
BuildRequires:  pkgconfig(rav1e)
BuildRequires:  pkgconfig(libvvdec)
# may be needed sson when gst adds encoder. To not lose this, let's add BR right away.
BuildRequires:  pkgconfig(libvvenc)
Requires:       gstreamer1.0-tools
Requires:       gstreamer1.0-plugins-base

%description
GStreamer is a streaming media framework based on graphs of filters
that operate on media data. Applications using this library can do
anything media-related, from real-time sound processing to playing
videos. Its plug-in-based architecture means that new data types or
processing capabilities can be added simply by installing new
plug-ins.

This package provides various plugins written in Rust.

%package devel
Summary:        GStreamer Streaming-Media Framework Plug-Ins development files
Group:          Development/Libraries/Other
Requires:       %{name} = %{version}
#Requires:       csound-devel

%description devel
GStreamer is a streaming media framework based on graphs of filters
that operate on media data. Applications using this library can do
anything media-related, from real-time sound processing to playing
videos. Its plug-in-based architecture means that new data types or
processing capabilities can be added simply by installing new plug-ins.

This package contains the pkgconfig development files for the rust plugins.

%prep
%autosetup -n gst-plugins-rs-gstreamer-%{version} -a2 -p1
#cargo_prep -v vendor
mkdir -p .cargo
cat >> .cargo/config.toml << EOF
[source.crates-io]
replace-with = "vendored-sources"

[source."git+https://github.com/gtk-rs/gtk-rs-core?branch=0.22"]
git = "https://github.com/gtk-rs/gtk-rs-core"
branch = "0.22"
replace-with = "vendored-sources"

[source."git+https://github.com/gtk-rs/gtk4-rs?branch=0.11"]
git = "https://github.com/gtk-rs/gtk4-rs"
branch = "0.11"
replace-with = "vendored-sources"

[source."git+https://github.com/rust-av/ffv1.git?rev=bd9eabfc14c9ad53c37b32279e276619f4390ab8"]
git = "https://github.com/rust-av/ffv1.git"
rev = "bd9eabfc14c9ad53c37b32279e276619f4390ab8"
replace-with = "vendored-sources"

[source."git+https://github.com/rust-av/flavors"]
git = "https://github.com/rust-av/flavors"
replace-with = "vendored-sources"

[source."git+https://gitlab.freedesktop.org/gstreamer/gstreamer-rs?branch=0.25"]
git = "https://gitlab.freedesktop.org/gstreamer/gstreamer-rs"
branch = "0.25"
replace-with = "vendored-sources"

[source.vendored-sources]
directory = "vendor"
EOF

%build
# Disable csound for now, bring issue upstream
#export CSOUND_LIB_DIR=%%{_libdir}
export RUSTFLAGS="%{build_rustflags}"
# as of plugins-rs 1.28.6, rust 1.97.1 and llvm 23.1.0-rc1.
# Disable LTO because error rustc-LLVM ERROR: expected function definition _RNvCslvstGAdgBpu_7___rustc12___rust_alloc to have an associated value info.
export RUSTFLAGS="-C lto=off -C debuginfo=1"

%meson \
	--default-library=shared \
	-Ddoc=disabled \
  	-Dwebp=enabled \
	-Ddav1d=enabled \
  	-Drav1e=enabled \
	-Dsodium=enabled \
	-Dcsound=disabled \
	-Dskia=disabled \
%if !%{build_vvdec} 
 	-Dvvdec=disabled \
%else
  	-Dvvdec=enabled \
%endif
	-Daws=disabled

# rustc at opt-level=3 with debuginfo=2 was SIGKILLed on gst-plugin-webrtc
# even at 4 jobs. Keep two jobs and line-tables only.
mem_kb=$(awk '/MemTotal/ { print $2 }' /proc/meminfo)
for cg in /sys/fs/cgroup/memory.max /sys/fs/cgroup/memory/memory.limit_in_bytes; do
	if [ -r "$cg" ]; then
		max=$(cat "$cg")
		case $max in
		max|"") ;;
		*)
			ck=$((max / 1024))
			if [ "$ck" -gt 0 ] && [ "$ck" -lt "$mem_kb" ]; then
				mem_kb=$ck
			fi
			;;
		esac
	fi
done
jobs=$((mem_kb / 4000000))
nproc=$(getconf _NPROCESSORS_ONLN)
if [ "$jobs" -lt 1 ]; then
	jobs=1
fi
if [ "$jobs" -gt "$nproc" ]; then
	jobs=$nproc
fi
if [ "$jobs" -gt 2 ]; then
	jobs=2
fi
echo "Limiting ninja and cargo to ${jobs} jobs (memory ${mem_kb} kB)"
export CARGO_BUILD_JOBS="$jobs"
LC_ALL=en_US.UTF-8 meson compile -C build -j"$jobs" --verbose

%install
export RUSTFLAGS="%{build_rustflags}"
%meson_install

# Install pkg-config development files
install -d %{buildroot}%{_libdir}/pkgconfig
install -m 644 build/plugins/*.pc \
    %{buildroot}%{_libdir}/pkgconfig/

mkdir -p %{buildroot}%{_datadir}/appdata
cp %{SOURCE4} %{buildroot}%{_datadir}/appdata/

%files
%license LICENSE-APACHE LICENSE-MIT
%doc README.md
%dir %{_libdir}/gstreamer-%{gst_branch}
%{_libdir}/gstreamer-%{gst_branch}/libgstcdg.so
%{_libdir}/gstreamer-%{gst_branch}/libgstclaxon.so
# Disable csound for now, bring issue upstream
#%%{_libdir}/gstreamer-%%{gst_branch}/libgstcsound.so
%{_libdir}/gstreamer-%{gst_branch}/libgstdav1d.so
%{_libdir}/gstreamer-%{gst_branch}/libgstfallbackswitch.so
%{_libdir}/gstreamer-%{gst_branch}/libgstffv1.so
#{_libdir}/gstreamer-%{gst_branch}/libgstfmp4.so
%{_libdir}/gstreamer-%{gst_branch}/libgstgif.so
%{_libdir}/gstreamer-%{gst_branch}/libgstgtk4.so
%{_libdir}/gstreamer-%{gst_branch}/libgsthlssink3.so
%{_libdir}/gstreamer-%{gst_branch}/libgsthsv.so
%{_libdir}/gstreamer-%{gst_branch}/libgstjson.so
%{_libdir}/gstreamer-%{gst_branch}/libgstlewton.so
%{_libdir}/gstreamer-%{gst_branch}/libgstlivesync.so
#{_libdir}/gstreamer-%{gst_branch}/libgstmp4.so
%{_libdir}/gstreamer-%{gst_branch}/libgstndi.so
%{_libdir}/gstreamer-%{gst_branch}/libgstraptorq.so
%{_libdir}/gstreamer-%{gst_branch}/libgstrav1e.so
%{_libdir}/gstreamer-%{gst_branch}/libgstregex.so
%{_libdir}/gstreamer-%{gst_branch}/libgstreqwest.so
%{_libdir}/gstreamer-%{gst_branch}/libgstrsaudiofx.so
%{_libdir}/gstreamer-%{gst_branch}/libgstrsclosedcaption.so
%{_libdir}/gstreamer-%{gst_branch}/libgstrsfile.so
%{_libdir}/gstreamer-%{gst_branch}/libgstrsflv.so
%{_libdir}/gstreamer-%{gst_branch}/libgstrsonvif.so
%{_libdir}/gstreamer-%{gst_branch}/libgstrspng.so
%{_libdir}/gstreamer-%{gst_branch}/libgstrsrtp.so
%{_libdir}/gstreamer-%{gst_branch}/libgstrstracers.so
%{_libdir}/gstreamer-%{gst_branch}/libgstrsvideofx.so
%{_libdir}/gstreamer-%{gst_branch}/libgstrswebp.so
%{_libdir}/gstreamer-%{gst_branch}/libgstrswebrtc.so
%{_libdir}/gstreamer-%{gst_branch}/libgstsodium.so
%{_libdir}/gstreamer-%{gst_branch}/libgstspotify.so
%{_libdir}/gstreamer-%{gst_branch}/libgsttextahead.so
%{_libdir}/gstreamer-%{gst_branch}/libgsttextwrap.so
%{_libdir}/gstreamer-%{gst_branch}/libgstthreadshare.so
%{_libdir}/gstreamer-%{gst_branch}/libgsttogglerecord.so
%{_libdir}/gstreamer-%{gst_branch}/libgsturiplaylistbin.so
%{_libdir}/gstreamer-%{gst_branch}/libgstwebrtchttp.so
%{_libdir}/gstreamer-%{gst_branch}/libgstgopbuffer.so
%{_libdir}/gstreamer-%{gst_branch}/libgsthlsmultivariantsink.so
%{_libdir}/gstreamer-%{gst_branch}/libgstmpegtslive.so
%{_libdir}/gstreamer-%{gst_branch}/libgstoriginalbuffer.so
%{_libdir}/gstreamer-%{gst_branch}/libgstquinn.so
%{_libdir}/gstreamer-%{gst_branch}/libgstrsinter.so
%{_libdir}/gstreamer-%{gst_branch}/libgstelevenlabs.so
%{_libdir}/gstreamer-%{gst_branch}/libgstrsanalytics.so
%{_libdir}/gstreamer-%{gst_branch}/libgstrsrtsp.so
%{_libdir}/gstreamer-%{gst_branch}/libgstspeechmatics.so
%{_libdir}/gstreamer-%{gst_branch}/libgststreamgrouper.so
%{_libdir}/gstreamer-%{gst_branch}/libgstvvdec.so
%{_libdir}/gstreamer-%{gst_branch}/libgstburn.so
%{_libdir}/gstreamer-%{gst_branch}/libgstdebugseimetainserter.so
%{_libdir}/gstreamer-%{gst_branch}/libgstdeepgram.so
%{_libdir}/gstreamer-%{gst_branch}/libgstdemucs.so
%{_libdir}/gstreamer-%{gst_branch}/libgsticecast.so
%{_libdir}/gstreamer-%{gst_branch}/libgstisobmff.so
%{_libdir}/gstreamer-%{gst_branch}/libgstrsaudioparsers.so
%{_libdir}/gstreamer-%{gst_branch}/libgsttextaccumulate.so
%{_libdir}/gstreamer-%{gst_branch}/libgstwhisper.so
%{_libdir}/gstreamer-%{gst_branch}/validate/libgstrsvalidate.so
%dir %{_datadir}/appdata
%{_datadir}/appdata/gstreamer-plugins-rs.appdata.xml
%{_bindir}/gst-webrtc-signalling-server

%files devel
%{_libdir}/pkgconfig/*.pc
