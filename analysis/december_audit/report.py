"""Generate only explicitly allowed aggregates. Never serialize the analysis frames to Git."""
from common import HERE
import integrate,ledger,figures
PUBLIC=HERE/'results'


def main():
    z,est=integrate.main()
    PUBLIC.mkdir(exist_ok=True)
    facts=ledger.build(est)
    figures.build(z,est)
    from publication import publish
    publish(facts)
    print('Finished aggregate report',len(facts),'ledger rows')


if __name__=='__main__':
    main()
