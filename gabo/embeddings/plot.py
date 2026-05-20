import numpy as np
import pandas as pd
import plotly.express as px


def scatter(
    coords: np.ndarray,
    articles: list[dict],
    color_by: list | None = None,
    title: str = "",
) -> None:
    df = pd.DataFrame(
        {
            "x": coords[:, 0],
            "y": coords[:, 1],
            "title": [a["title"] for a in articles],
            "description": [a["description"] for a in articles],
            "color": color_by if color_by is not None else ["all"] * len(articles),
        }
    )
    df["hover_text"] = df["description"]

    fig = px.scatter(
        df,
        x="x",
        y="y",
        color="color",
        hover_name="title",
        hover_data={"hover_text": True, "x": False, "y": False, "color": False},
        title=title,
        labels={"color": "Topic"},
    )
    fig.update_traces(marker_size=10)
    fig.update_layout(hoverlabel=dict(bgcolor="white", font_size=13, namelength=-1))
    fig.show()
