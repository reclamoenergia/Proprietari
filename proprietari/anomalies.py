from __future__ import annotations

from proprietari.models import AnomalyRecord, ParcelMetadata


def build_anomaly(
    file_pdf: str,
    tipo_anomalia: str,
    dettaglio: str,
    parcel: ParcelMetadata | None = None,
) -> AnomalyRecord:
    return AnomalyRecord(
        file_pdf=file_pdf,
        tipo_anomalia=tipo_anomalia,
        dettaglio=dettaglio,
        comune=parcel.comune if parcel else None,
        foglio=parcel.foglio if parcel else None,
        particella=parcel.particella if parcel else None,
    )
