from fastapi import FastAPI, HTTPException, Query, status
from pydantic import BaseModel, Field
from enum import Enum

app = FastAPI()

carriers = [
    {"id": 1, "code": "GHN", "name": "Giao Hang Nhanh", "max_weight_capacity": 5000, "status": "ACTIVE"},
    {"id": 2, "code": "GHTK", "name": "Giao Hang Tiet Kiem", "max_weight_capacity": 3000, "status": "ACTIVE"},
    {"id": 3, "code": "VTP", "name": "Viettel Post", "max_weight_capacity": 10000, "status": "SUSPENDED"}
]

shipments = [
    {
        "id": 1,
        "carrier_id": 1,
        "order_reference": "ORD-2026-001",
        "total_weight": 4200,
        "dispatch_date": "2026-07-01",
        "shift": "MORNING"
    }
]

class CarrierStatus(str, Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    SUSPENDED = "SUSPENDED"
    
class ShipmentStatus(str, Enum):
    MORNING = "MORNING"
    AFTERNOON = "AFTERNOON"
    NIGHT = "NIGHT"

class CarrierSchema(BaseModel):
    code: str
    name: str = Field(min_length=3)
    max_weight_capacity: int = Field(gt=0)
    status: CarrierStatus


class ShipmentSchema(BaseModel):
    carrier_id: int
    order_reference: str
    total_weight: int = Field(gt=0)
    dispatch_date: str
    shift: ShipmentStatus


@app.post("/carriers", status_code=status.HTTP_201_CREATED)
def create_carrier(carrier: CarrierSchema):
    if next((c for c in carriers if c["code"].lower() == carrier.code.lower()), None):
        raise HTTPException(status_code=409, detail="Carrier code already exists")
    new_carrier = {
        "id": len(carriers) + 1,
        **carrier.model_dump()
    }
    carriers.append(new_carrier)
    return {
        "message": "Create carrier successfully",
        "data": new_carrier
    }


@app.get("/carriers")
def get_carriers(
    keyword: str | None = Query(default=None),
    status: CarrierStatus | None = Query(default=None),
    min_weight: int | None = Query(default=None)
):
    result = carriers
    if keyword:
        result = [
            c for c in result
            if keyword.lower() in c["code"].lower()
            or keyword.lower() in c["name"].lower()
        ]
    if status:
        result = [c for c in result if c["status"] == status]
    if min_weight is not None:
        result = [c for c in result if c["max_weight_capacity"] >= min_weight]
    return {
        "message": "Get carriers successfully",
        "data": result
    }


@app.get("/carriers/{carrier_id}")
def get_carrier(carrier_id: int):
    carrier = next((c for c in carriers if c["id"] == carrier_id), None)
    if carrier is None:
        raise HTTPException(status_code=404, detail="Carrier not found")
    return {
        "message": "Get carrier successfully",
        "data": carrier
    }


@app.put("/carriers/{carrier_id}")
def update_carrier(carrier_id: int, payload: CarrierSchema):
    carrier = next((c for c in carriers if c["id"] == carrier_id), None)
    if carrier is None:
        raise HTTPException(status_code=404, detail="Carrier not found")
    duplicate = next(
        (
            c for c in carriers
            if c["code"].lower() == payload.code.lower()
            and c["id"] != carrier_id
        ),
        None
    )
    if duplicate:
        raise HTTPException(status_code=409, detail="Carrier code already exists")
    carrier.update(payload.model_dump())
    carrier["id"] = carrier_id
    return {
        "message": "Update carrier successfully",
        "data": carrier
    }


@app.delete("/carriers/{carrier_id}")
def delete_carrier(carrier_id: int):
    carrier = next((c for c in carriers if c["id"] == carrier_id), None)
    if carrier is None:
        raise HTTPException(status_code=404, detail="Carrier not found")
    carriers.remove(carrier)
    return {
        "message": "Delete carrier successfully"
    }


@app.post("/shipments", status_code=status.HTTP_201_CREATED)
def create_shipment(shipment: ShipmentSchema):
    carrier = next((c for c in carriers if c["id"] == shipment.carrier_id), None)
    if carrier is None:
        raise HTTPException(status_code=404, detail="Carrier not found")
    if carrier["status"] != "ACTIVE":
        raise HTTPException(status_code=400, detail="Carrier is not active")
    if shipment.total_weight > carrier["max_weight_capacity"]:
        raise HTTPException(status_code=400, detail="Weight exceeds carrier capacity")
    duplicate = next(
        (
            s for s in shipments
            if s["carrier_id"] == shipment.carrier_id
            and s["dispatch_date"] == shipment.dispatch_date
            and s["shift"] == shipment.shift
        ),
        None
    )
    if duplicate:
        raise HTTPException(
            status_code=409,
            detail="Carrier already has a shipment"
        )
    new_shipment = {
        "id": len(shipments) + 1,
        **shipment.model_dump()
    }
    shipments.append(new_shipment)
    return {
        "message": "Create shipment successfully",
        "data": new_shipment
    }


@app.get("/shipments")
def get_shipments():
    return {
        "message": "Get shipments successfully",
        "data": shipments
    }