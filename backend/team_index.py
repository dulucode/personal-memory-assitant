"""Transactional derived passage index. Raw documents remain the source of truth."""
import hashlib
from collections import Counter
from . import team_retrieval as retrieval

VERSION = 3


def _remove_title_terms(db, identity):
    old=db.execute('SELECT space,title_terms FROM document_retrieval WHERE id=?',(identity,)).fetchone()
    if old:
        db.executemany('UPDATE space_title_terms SET frequency=frequency-1 WHERE space=? AND term=?',
                       ((old[0],term) for term in old[1].split()))
        db.execute('DELETE FROM space_title_terms WHERE space=? AND frequency=0',(old[0],))


def index_document(db, identity, space, title, body, version):
    title_terms = ' '.join(retrieval.tokenize(title))
    body_terms = ' '.join(retrieval.tokenize(body))
    existing=db.execute('SELECT 1 FROM document_retrieval WHERE id=?',(identity,)).fetchone()
    if existing:_remove_title_terms(db,identity)
    db.executemany('''INSERT INTO space_title_terms VALUES (?,?,1)
        ON CONFLICT(space,term) DO UPDATE SET frequency=frequency+1''',((space,term) for term in title_terms.split()))
    if existing:db.execute('DELETE FROM document_passages WHERE id=?', (identity,))
    db.execute('INSERT OR REPLACE INTO document_retrieval VALUES (?,?,?,?,?,?)',
               (identity, space, version, hashlib.sha256(body.encode()).hexdigest(), title_terms, body_terms))
    # A title-only row prevents a large body from penalizing title retrieval.
    rows = [(identity, space, 0, 0, title_terms, '')]
    for start, end in retrieval.units(body):
        rows.append((identity, space, start, end, title_terms,
                     ' '.join(retrieval.tokenize(body[start:end]))))
    db.executemany('INSERT INTO document_passages VALUES (?,?,?,?,?,?)', rows)


def ensure(db):
    if db.execute('PRAGMA user_version').fetchone()[0] >= VERSION:
        return
    # Called after BEGIN IMMEDIATE; creation, backfill and version change roll
    # back together on failure. No partial index is exposed to another request.
    db.execute('''CREATE TABLE document_retrieval(
        id TEXT PRIMARY KEY REFERENCES documents(id) ON DELETE CASCADE,
        space TEXT NOT NULL REFERENCES spaces(id),
        version INTEGER NOT NULL,body_sha256 TEXT NOT NULL,
        title_terms TEXT NOT NULL,body_terms TEXT NOT NULL)''')
    db.execute('''CREATE TABLE space_title_terms(space TEXT NOT NULL REFERENCES spaces(id),
        term TEXT NOT NULL,frequency INTEGER NOT NULL CHECK(frequency>=0),PRIMARY KEY(space,term))''')
    db.execute('''CREATE VIRTUAL TABLE document_passages USING fts5(
        id UNINDEXED,space UNINDEXED,start UNINDEXED,end UNINDEXED,title,body)''')
    for row in db.execute('SELECT id,space,title,body,version FROM documents').fetchall():
        index_document(db, *tuple(row))
    db.execute('PRAGMA user_version=3')


def remove(db, identity):
    _remove_title_terms(db,identity)
    db.execute('DELETE FROM document_passages WHERE id=?', (identity,))
    db.execute('DELETE FROM document_retrieval WHERE id=?', (identity,))


def health(db, org=None):
    where = ' WHERE s.org=?' if org else ''
    args = (org,) if org else ()
    missing = db.execute('''SELECT count(*) FROM documents d JOIN spaces s ON s.id=d.space
        LEFT JOIN document_retrieval r ON r.id=d.id''' + where +
        (' AND ' if org else ' WHERE ') + '''(r.id IS NULL OR r.version!=d.version OR (d.id,d.space) NOT IN(
            SELECT id,space FROM document_passages WHERE start=0 AND end=0))''', args).fetchone()[0]
    # No source text or query is returned by operational checks.
    orphan = db.execute('''SELECT count(*) FROM document_passages p JOIN spaces s ON s.id=p.space
        LEFT JOIN documents d ON d.id=p.id AND d.space=p.space''' + where +
        (' AND ' if org else ' WHERE ') + 'd.id IS NULL', args).fetchone()[0]
    expected=Counter((row[0],term) for row in db.execute('''SELECT r.space,r.title_terms
        FROM document_retrieval r JOIN spaces s ON s.id=r.space'''+where,args) for term in row[1].split())
    actual={(row[0],row[1]):row[2] for row in db.execute('''SELECT t.space,t.term,t.frequency
        FROM space_title_terms t JOIN spaces s ON s.id=t.space'''+where,args)}
    wrong=sum(expected.get(key,0)!=actual.get(key,0) for key in expected.keys()|actual.keys())
    return {'missing_or_stale_passage_documents': missing, 'orphan_passages': orphan,
            'title_frequency_mismatches':wrong}
