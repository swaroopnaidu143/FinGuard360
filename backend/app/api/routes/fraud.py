
import logging

from fastapi import APIRouter, HTTPException

from backend.app.schemas.fraud import (
    FraudPredictionRequest,
    FraudPredictionResponse
)

from backend.app.ml.predictor import (
    predict_fraud,
    load_model
)


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/fraud",
    tags=["Fraud Detection"]
)


@router.get("/model-info")
def model_information():

    try:

        artifact = load_model()

        return {
            "status": "ready",
            "model_name": artifact["model_name"],
            "model_version": artifact["model_version"],
            "threshold": artifact["threshold"],
            "features": artifact["features"],
            "dataset": artifact["dataset"],
            "synthetic_model": True
        }

    except FileNotFoundError:

        raise HTTPException(
            status_code=503,
            detail="Fraud detection model unavailable"
        )

    except Exception:

        logger.exception("Model loading failed")

        raise HTTPException(
            status_code=500,
            detail="Unable to load model"
        )


@router.post(
    "/predict",
    response_model=FraudPredictionResponse
)
def fraud_prediction(
    request: FraudPredictionRequest
):

    try:

        return predict_fraud(
            **request.model_dump()
        )

    except FileNotFoundError:

        raise HTTPException(
            status_code=503,
            detail="Fraud detection model unavailable"
        )

    except Exception:

        logger.exception("Fraud prediction failed")

        raise HTTPException(
            status_code=500,
            detail="Fraud prediction failed"
        )
