"""The list worlds, asked through the same door: the loop is loaded, a list problem comes, the old path answers. Same program, same world as on record."""
import sys,os,runpy; sys.path[:0]=["/home/claude/neumann/stage3/whole"]; import whole
P=whole.PR; sys.argv=[P+"/cell.py","P-e","e1",sys.argv[1],"/tmp/g1"]; sys.path.remove("/home/claude/neumann/stage3/whole"); runpy.run_path(P+"/cell.py",run_name="__main__")
