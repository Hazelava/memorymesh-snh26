import benchmark


def test_benchmark_is_deterministic_and_memorymesh_wins():
    a, b = benchmark.run(), benchmark.run()
    assert a["overall"] == b["overall"]
    assert a["total_cases"] == 50 and a["total_queries"] >= 80
    o = a["overall"]
    assert o["MemoryMesh"] >= 0.95
    assert o["MemoryMesh"] > o["Last-write-wins"] > o["Append-all"]
    assert a["memory_mesh_failures"] == []
