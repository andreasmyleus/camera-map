from app.pipeline.graph import ImagePoint, sequence_edges, spatial_edges


def test_sequence_edges_connect_consecutive():
    pts = [
        ImagePoint(id="a", sequence_id="s1", seq_index=0, lat=60.0, lon=19.9),
        ImagePoint(id="b", sequence_id="s1", seq_index=1, lat=60.001, lon=19.9),
    ]
    edges = sequence_edges(pts)
    pairs = {(e.from_id, e.to_id) for e in edges}
    assert ("a", "b") in pairs
    assert ("b", "a") in pairs
    assert all(e.kind == "sequence" for e in edges)


def test_spatial_edges_link_across_sequences_within_threshold():
    pts = [
        ImagePoint(id="a", sequence_id="s1", seq_index=0, lat=60.0, lon=19.9),
        ImagePoint(id="b", sequence_id="s2", seq_index=0, lat=60.00005, lon=19.9),  # ~5 m away
        ImagePoint(id="c", sequence_id="s2", seq_index=1, lat=61.0, lon=19.9),      # far away
    ]
    edges = spatial_edges(pts, threshold_m=15.0)
    pairs = {(e.from_id, e.to_id) for e in edges}
    assert ("a", "b") in pairs
    assert ("a", "c") not in pairs
    assert all(e.kind == "spatial" for e in edges)
