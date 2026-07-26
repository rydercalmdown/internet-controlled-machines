from pydantic import BaseModel, Field


class PersonDetection(BaseModel):
    x: float = Field(..., description="Normalized center x of the bounding box (0-1)", examples=[0.5031])
    y: float = Field(..., description="Normalized center y of the bounding box (0-1)", examples=[0.4976])
    width: float = Field(..., description="Normalized box width (0-1)", examples=[0.1823])
    height: float = Field(..., description="Normalized box height (0-1)", examples=[0.5721])
    confidence: float = Field(..., description="YOLO detection confidence (0-1)", examples=[0.87])


class ObjectDetection(PersonDetection):
    label: str = Field(..., description="COCO class name, e.g. 'person', 'chair', 'cup'", examples=["chair"])


class PoseLandmark(BaseModel):
    x: float = Field(..., description="Normalized x (0-1)", examples=[0.503])
    y: float = Field(..., description="Normalized y (0-1)", examples=[0.147])
    visibility: float = Field(..., description="Landmark visibility/confidence (0-1)", examples=[0.98])


class PeopleResponse(BaseModel):
    timestamp: float = Field(..., description="Unix timestamp of this snapshot", examples=[1785000000.0])
    people: list[PersonDetection]
    stale: bool = Field(
        ..., description="True if nothing has arrived from the local capture process recently"
    )


class ObjectsResponse(BaseModel):
    timestamp: float = Field(..., examples=[1785000000.0])
    objects: list[ObjectDetection]
    stale: bool


class PosesResponse(BaseModel):
    timestamp: float = Field(..., examples=[1785000000.0])
    poses: list[list[PoseLandmark]] = Field(
        ..., description="One array of 33 BlazePose landmarks (in fixed order) per detected person"
    )
    stale: bool


class HealthResponse(BaseModel):
    status: str = Field(..., examples=["ok"])
