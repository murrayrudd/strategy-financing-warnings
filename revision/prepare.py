from study import *
if __name__=='__main__':
    cache,dest=map(Path,sys.argv[1:3])
    if not cache.exists():development(cache)
    fit(cache,dest)
