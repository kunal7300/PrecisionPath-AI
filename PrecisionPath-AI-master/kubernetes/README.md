# PrecisionPath AI Kubernetes Deployment

This directory contains Kubernetes manifests for deploying PrecisionPath AI in a production environment with high availability and scalability.

## Components

- **StatefulSets**: Used for the backend and ML services to maintain stable, unique network identifiers and persistent storage
- **Services**: Headless services for StatefulSets and ClusterIP services for load balancing
- **Ingress**: Nginx ingress configuration with TLS
- **ConfigMaps and Secrets**: For storing application configuration and sensitive data
- **HPA**: Horizontal Pod Autoscaling for automatic scaling based on resource utilization
- **PDB**: Pod Disruption Budgets to ensure high availability during maintenance
- **Network Policies**: To restrict communication between services

## Multi-Node Deployment

This configuration ensures that the application runs in a multi-node, highly available setup:

1. **Backend Service**: Runs as a StatefulSet with 3 replicas minimum, with pod anti-affinity to spread across nodes
2. **ML Service**: Runs as a StatefulSet with 2 replicas minimum, with GPU support and pod anti-affinity
3. **Frontend**: Deployed as a standard Deployment with multiple replicas
4. **Horizontal Auto-Scaling**: Both backend and ML services will automatically scale based on CPU and memory usage
5. **Pod Disruption Budgets**: Ensure that a minimum number of replicas are always available

## Prerequisites

- Kubernetes 1.23+
- Nginx Ingress Controller
- Cert-Manager for TLS certificates
- Storage Class that supports ReadWriteMany for shared storage

## Deployment

1. Create the namespace:
   ```bash
   kubectl create namespace precisionpath
   ```

2. Create ConfigMaps and Secrets:
   ```bash
   kubectl apply -f config.yaml
   kubectl apply -f secrets.yaml
   ```

3. Deploy the database (if using an in-cluster database):
   ```bash
   kubectl apply -f database-statefulset.yaml
   ```

4. Deploy the backend and ML services:
   ```bash
   kubectl apply -f backend-statefulset.yaml
   kubectl apply -f ml-statefulset.yaml
   ```

5. Deploy the frontend:
   ```bash
   kubectl apply -f frontend-deployment.yaml
   ```

6. Apply the networking configuration:
   ```bash
   kubectl apply -f ingress.yaml
   kubectl apply -f network-policy.yaml
   ```

7. Apply autoscaling and PDBs:
   ```bash
   kubectl apply -f hpa.yaml
   kubectl apply -f pdb.yaml
   ```

## Monitoring

- Use the `/health` and `/ready` endpoints to monitor service health
- The `/metrics` endpoint provides Prometheus metrics for monitoring
- Set up alerts for when the number of available replicas drops below the minimum

## Backup and Disaster Recovery

- Database backups should be scheduled regularly
- PersistentVolumeClaims should use a storage class that supports snapshots
- Consider implementing a DR strategy with geo-replication for critical data
