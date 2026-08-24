from aios_track2.data.model_z import WellLocation
from aios_track2.graph import augment_with_neighbor_mean, build_knn_graph


def test_knn_graph_is_deterministic_and_symmetric() -> None:
    locations = (
        WellLocation("A", "G", 0, 0),
        WellLocation("B", "G", 1, 0),
        WellLocation("C", "G", 10, 0),
    )
    graph = build_knn_graph(locations, k=1, region_size=5)
    assert graph.neighbors("A") == ("B",)
    assert "A" in graph.neighbors("B")
    assert graph.regions == {"A": "r0_0", "B": "r0_0", "C": "r2_0"}


def test_graph_conditioning_appends_neighbor_mean_without_replacing_base_features() -> None:
    locations = (WellLocation("A", "G", 0, 0), WellLocation("B", "G", 1, 0))
    graph = build_knn_graph(locations, k=1)
    augmented = augment_with_neighbor_mean({"A": [1.0, 2.0], "B": [3.0, 4.0]}, graph)
    assert augmented["A"].tolist() == [1.0, 2.0, 3.0, 4.0]
    assert augmented["B"].tolist() == [3.0, 4.0, 1.0, 2.0]
