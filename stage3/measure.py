import resource, subprocess, sys, time
t=time.time(); r=subprocess.run(sys.argv[1:])
u=resource.getrusage(resource.RUSAGE_CHILDREN)
print("PEAK_RSS_MB", round(u.ru_maxrss/1024,1), "WALL_S", round(time.time()-t,1), "PROC_CPU_S", round(u.ru_utime+u.ru_stime,2), flush=True)
