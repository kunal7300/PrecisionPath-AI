# Database Backup and Disaster Recovery Procedures

This document outlines the database backup, disaster recovery, and data retention procedures for PrecisionPath AI. It describes the automated backup system, restoration procedures, and provides guidance for handling disaster scenarios.

## Table of Contents

1. [Backup Strategy](#backup-strategy)
2. [Backup Types](#backup-types)
3. [Backup Locations](#backup-locations)
4. [Retention Policy](#retention-policy)
5. [Monitoring and Verification](#monitoring-and-verification)
6. [Disaster Recovery Procedures](#disaster-recovery-procedures)
7. [Testing Recovery Procedures](#testing-recovery-procedures)
8. [Data Retention Compliance](#data-retention-compliance)

## Backup Strategy

PrecisionPath AI implements a comprehensive backup strategy to ensure data integrity and availability. The strategy includes:

- **Automated regular backups**: Daily full backups and more frequent incremental backups
- **Multiple storage locations**: Both local and cloud storage for redundancy
- **Retention policies**: Tiered retention for short, medium, and long-term backups
- **Verification**: Regular testing of backup integrity and restoration procedures
- **Monitoring**: Alerts for backup failures or issues

## Backup Types

### Full Backup
A complete backup of all database collections, indexes, and metadata. Full backups are scheduled daily during off-peak hours (typically 2:00 AM local time).

### Incremental Backup
Only backs up data that has changed since the last full backup. These are scheduled every 4 hours to minimize data loss in case of failure.

## Backup Locations

All backups are stored in multiple locations to ensure redundancy:

1. **Local Storage**: Fast access for quick restoration, stored on a separate volume from the primary database
2. **Cloud Storage**: For off-site redundancy, stored in the configured cloud provider (AWS S3, Azure Blob Storage, etc.)

## Retention Policy

The backup retention policy follows a tiered approach:

1. **Short-term retention (7 days)**:
   - Daily backups are kept for 7 days
   - All incremental backups are kept for 3 days

2. **Medium-term retention (30 days)**:
   - Weekly backups (Sunday full backup) are kept for 30 days

3. **Long-term retention (365 days)**:
   - Monthly backups (first Sunday of each month) are kept for 365 days

## Monitoring and Verification

1. **Backup Monitoring**:
   - All backup operations are logged
   - Failed backups trigger alerts to the operations team
   - Success/failure metrics are tracked in Prometheus/Grafana

2. **Verification**:
   - Weekly automated restore tests to a test environment
   - Monthly integrity checks on all active backups

## Disaster Recovery Procedures

### Scenario 1: Database Corruption

1. Stop the application services to prevent further writes
2. Assess the extent of corruption
3. If partial corruption:
   a. Export non-corrupted data if possible
   b. Restore the most recent backup
   c. Reconcile any data discrepancies
4. If complete corruption:
   a. Restore the most recent full backup
   b. Apply any subsequent incremental backups
5. Verify data integrity before resuming services
6. Restart application services

### Scenario 2: Hardware Failure

1. Activate standby database instance if available
2. If no standby is available:
   a. Provision new database infrastructure
   b. Restore the most recent backup
   c. Verify data integrity
3. Update connection strings in application configuration
4. Restart application services
5. Monitor for any issues

### Scenario 3: Data Center Outage

1. Activate disaster recovery site if available
2. If no DR site:
   a. Provision infrastructure in an alternate region
   b. Restore from cloud-stored backups
   c. Verify data integrity
3. Update DNS and/or load balancer configurations
4. Gradually route traffic to the new environment
5. Monitor for any issues

### Scenario 4: Accidental Data Deletion

1. Stop the services affected by the deletion
2. Identify the extent and time of deletion
3. Select the most recent backup from before the deletion
4. Perform a targeted restore of the affected data
5. Verify restored data
6. Resume services

## Restoration Instructions

### Using the Restore Script

```bash
# Restore the most recent backup
python backend/scripts/restore_db.py --most-recent

# Restore a specific backup by ID
python backend/scripts/restore_db.py --backup-id <backup-id>

# Restore from cloud storage and drop existing collections
python backend/scripts/restore_db.py --filename <filename> --from-cloud --drop

# List available backups
python backend/scripts/restore_db.py --list
```

### Manual Restoration

In case the restore script is unavailable:

1. Locate the backup file (in `BACKUP_PATH` or cloud storage)
2. For compressed backups:
   ```bash
   mongorestore --uri=<mongodb-uri> --archive=<backup-file> --gzip
   ```
3. For uncompressed backups:
   ```bash
   mongorestore --uri=<mongodb-uri> --archive=<backup-file>
   ```
4. To drop existing collections before restore:
   ```bash
   mongorestore --uri=<mongodb-uri> --archive=<backup-file> --drop
   ```

## Testing Recovery Procedures

The recovery procedures should be tested regularly to ensure they work as expected:

1. **Quarterly full recovery tests**:
   - Restore to a separate test environment
   - Verify application functionality with restored data
   - Document any issues found and improve processes

2. **Monthly partial recovery tests**:
   - Test restoration of individual collections
   - Verify data integrity and relationships

## Data Retention Compliance

PrecisionPath AI's backup and retention policies are designed to comply with relevant regulations including:

1. **HIPAA** (Health Insurance Portability and Accountability Act)
   - Protected Health Information (PHI) is encrypted in all backups
   - Backup access is logged and audited

2. **GDPR** (General Data Protection Regulation)
   - Data subjects can request deletion ("right to be forgotten")
   - Procedures exist to remove specific user data from backups when legally required

3. **Industry-specific regulations**
   - Retention periods align with medical imaging data requirements
   - Secure storage complies with healthcare data protection standards

### Data Deletion Requests

When a data subject requests deletion under GDPR or similar regulations:

1. Data is deleted from the live database
2. A record of the deletion request is maintained
3. When backups containing this data expire according to retention policy, they are securely destroyed
4. For urgent requests requiring immediate removal from backups:
   a. New sanitized backups are created excluding the specified data
   b. Original backups are securely destroyed

---

## Automated Backup Schedule

| Time          | Type        | Retention |
|---------------|-------------|-----------|
| 2:00 AM Daily | Full        | 7 days    |
| Every 4 hours | Incremental | 3 days    |
| Sunday 2:00 AM| Full        | 30 days   |
| 1st of Month  | Full        | 365 days  |

---

**Note**: This document should be reviewed and updated quarterly or whenever significant changes are made to the database infrastructure or backup system.

**Last Updated**: June 12, 2025
**Next Review**: September 12, 2025
