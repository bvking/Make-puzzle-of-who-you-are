"""memoire_mac.py — mémoire d'un processus macOS sans dépendance (ctypes, libproc).

empreinte(pid) → dict en Mo : « actuelle » (ri_phys_footprint, la colonne « Memory » du Moniteur
d'activité), « max » (ri_lifetime_max_phys_footprint, pic depuis le lancement), « resident »
(ri_resident_size). Même mesure que /usr/bin/footprint ; RSS (ps) sous-estime la mémoire GPU/IOSurface
de TouchDesigner (mesuré en J8 : RSS 0,36 Go contre une empreinte de 2,8 Go).
Aucune donnée de visage : seulement des tailles. Lecture d'un autre processus du même utilisateur
autorisée par macOS (proc_pid_rusage).
"""
import ctypes
import ctypes.util
import os

RUSAGE_INFO_V4 = 4


class _RUsageInfoV4(ctypes.Structure):
	# <sys/resource.h>, struct rusage_info_v4 (macOS 10.14 et suivants).
	_fields_ = [('ri_uuid', ctypes.c_uint8 * 16)] + [(n, ctypes.c_uint64) for n in (
		'ri_user_time', 'ri_system_time', 'ri_pkg_idle_wkups', 'ri_interrupt_wkups', 'ri_pageins',
		'ri_wired_size', 'ri_resident_size', 'ri_phys_footprint', 'ri_proc_start_abstime',
		'ri_proc_exit_abstime', 'ri_child_user_time', 'ri_child_system_time', 'ri_child_pkg_idle_wkups',
		'ri_child_interrupt_wkups', 'ri_child_pageins', 'ri_child_elapsed_abstime', 'ri_diskio_bytesread',
		'ri_diskio_byteswritten', 'ri_cpu_time_qos_default', 'ri_cpu_time_qos_maintenance',
		'ri_cpu_time_qos_background', 'ri_cpu_time_qos_utility', 'ri_cpu_time_qos_legacy',
		'ri_cpu_time_qos_user_initiated', 'ri_cpu_time_qos_user_interactive', 'ri_billed_system_time',
		'ri_serviced_system_time', 'ri_logical_writes', 'ri_lifetime_max_phys_footprint', 'ri_instructions',
		'ri_cycles', 'ri_billed_energy', 'ri_serviced_energy', 'ri_interval_max_phys_footprint',
		'ri_runnable_time')]


_lib = None


def _libproc():
	global _lib
	if _lib is None:
		_lib = ctypes.CDLL(ctypes.util.find_library('proc') or '/usr/lib/libproc.dylib', use_errno=True)
		_lib.proc_pid_rusage.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.POINTER(_RUsageInfoV4)]
		_lib.proc_pid_rusage.restype = ctypes.c_int
	return _lib


def empreinte(pid=None):
	"""Mémoire du processus pid (par défaut : ce processus), en Mo. None si la lecture échoue."""
	if os.uname().sysname != 'Darwin':
		return None
	info = _RUsageInfoV4()
	if _libproc().proc_pid_rusage(int(pid or os.getpid()), RUSAGE_INFO_V4, ctypes.byref(info)) != 0:
		return None
	mo = 1.0 / (1024.0 * 1024.0)
	return {'actuelle': round(info.ri_phys_footprint * mo, 1), 'max': round(info.ri_lifetime_max_phys_footprint * mo, 1),
		'resident': round(info.ri_resident_size * mo, 1)}


if __name__ == '__main__':
	import sys
	for p in sys.argv[1:] or [os.getpid()]:
		print(p, empreinte(int(p)))
