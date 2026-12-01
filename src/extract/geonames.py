import io,zipfile
from src.config import GEO
from src.extract.common import fetch,save

def parse(body):
    with zipfile.ZipFile(io.BytesIO(body)) as z:
        return [line.split('\t') for line in z.read('LB.txt').decode('utf-8').splitlines()]
def extract(raw):
    response=fetch(GEO); rows=parse(response.content)
    return [save(raw,'LB.zip',response,'geonames',len(rows))]
