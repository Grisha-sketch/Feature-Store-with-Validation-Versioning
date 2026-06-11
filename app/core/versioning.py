from sqlalchemy.orm import Session
from app.db.models import FeatureRecord


class VersionManager:
    """
    Manages version numbers for each feature set.
    Every time new feature data is submitted, the version increments by 1.

    Example:
    - First submission of 'customer_features' → version 1
    - Second submission of 'customer_features' → version 2
    - Third submission of 'customer_features' → version 3
    """

    def get_next_version(self, feature_set_name: str, db: Session) -> int:
        """
        Get the next version number for a feature set.
        Queries the database for the latest version and increments by 1.
        """
        # Find the latest version stored in the database
        latest = (
            db.query(FeatureRecord)
            .filter(FeatureRecord.feature_set_name == feature_set_name)
            .order_by(FeatureRecord.version.desc())
            .first()
        )

        if latest is None:
            return 1  # First submission starts at version 1

        return latest.version + 1

    def get_latest_version(self, feature_set_name: str, db: Session) -> int:
        """
        Get the current latest version number for a feature set.
        Returns 0 if no versions exist yet.
        """
        latest = (
            db.query(FeatureRecord)
            .filter(FeatureRecord.feature_set_name == feature_set_name)
            .order_by(FeatureRecord.version.desc())
            .first()
        )

        if latest is None:
            return 0

        return latest.version

    def list_versions(self, feature_set_name: str, db: Session) -> list:
        """
        List all versions available for a feature set.
        Returns a list of version numbers in ascending order.
        """
        records = (
            db.query(FeatureRecord.version)
            .filter(FeatureRecord.feature_set_name == feature_set_name)
            .order_by(FeatureRecord.version.asc())
            .all()
        )

        return [r.version for r in records]

    def version_exists(self, feature_set_name: str, version: int, db: Session) -> bool:
        """
        Check if a specific version exists for a feature set.
        """
        record = (
            db.query(FeatureRecord)
            .filter(
                FeatureRecord.feature_set_name == feature_set_name,
                FeatureRecord.version == version
            )
            .first()
        )

        return record is not None


# Single shared instance
version_manager = VersionManager()