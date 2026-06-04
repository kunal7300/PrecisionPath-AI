import React, { useState, useEffect, lazy, Suspense } from 'react';
import { useParams } from 'react-router-dom';
import { useApi } from '../../hooks/useApi';
import LoadingSpinner from '../common/LoadingSpinner';
import MedicalScanViewer from '../visualization/MedicalScanViewer';
import { base64ToDataURL } from '../../utils/visualization';

// Lazy load the advanced visualization components to improve initial load performance
const Medical3DViewer = lazy(() => import('../visualization/Medical3DViewer'));
const MultiSliceViewer = lazy(() => import('../visualization/MultiSliceViewer'));

const ScanResults = () => {
  const { scanId } = useParams();  const [scan, setScan] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [viewMode, setViewMode] = useState('2d'); // '2d', '3d', or 'slices'
  const [has3DData, setHas3DData] = useState(false);
  const [hasMultipleSlices, setHasMultipleSlices] = useState(false);
  const { get } = useApi();  useEffect(() => {
    const fetchScanResults = async () => {
      try {
        const data = await get(`/api/v1/scans/${scanId}`);
        setScan(data);
        
        // Check if 3D data is available
        setHas3DData(Boolean(data.volumeData || data.has3D || 
          (data.scanType === 'brain' && data.slices && data.slices.length > 5)));
          
        // Check if multiple slices are available
        setHasMultipleSlices(Boolean(data.slices && data.slices.length > 1));
      } catch (err) {
        console.error('Failed to fetch scan results:', err);
        setError('Failed to load scan results. Please try again later.');
      } finally {
        setLoading(false);
      }
    };

    fetchScanResults();
  }, [scanId, get]);

  if (loading) {
    return (
      <div className="flex justify-center items-center h-64">
        <LoadingSpinner />
        <span className="ml-3 text-gray-700">Processing scan...</span>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded">
        {error}
      </div>
    );
  }

  if (!scan) {
    return (
      <div className="text-center py-10">
        <h2 className="text-2xl font-bold text-gray-700">Scan not found</h2>
        <p className="mt-2 text-gray-500">The scan you're looking for doesn't exist or was deleted.</p>
      </div>
    );
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="mb-8">
        <h2 className="text-2xl font-bold">Scan Results</h2>
        <p className="text-gray-600">Patient ID: {scan.patientId}</p>
        <p className="text-gray-600">
          Date: {new Date(scan.createdAt).toLocaleDateString()}
        </p>
        <p className="text-gray-600">Status: {scan.status}</p>
        <p className="text-gray-600">Type: {scan.scanType}</p>
      </div>      {scan.status === 'completed' ? (
        <div className="grid grid-cols-1 gap-8">          {/* View toggle buttons */}
          {(has3DData || hasMultipleSlices) && (
            <div className="flex justify-end">
              <div className="inline-flex rounded-md shadow-sm" role="group">
                <button
                  type="button"
                  onClick={() => setViewMode('2d')}
                  className={`px-4 py-2 text-sm font-medium ${
                    viewMode === '2d' 
                      ? 'bg-blue-600 text-white'
                      : 'bg-white text-gray-700 hover:bg-gray-50'
                  } border border-gray-200 rounded-l-lg`}
                >
                  2D View
                </button>
                {hasMultipleSlices && (
                  <button
                    type="button"
                    onClick={() => setViewMode('slices')}
                    className={`px-4 py-2 text-sm font-medium ${
                      viewMode === 'slices'
                        ? 'bg-blue-600 text-white'
                        : 'bg-white text-gray-700 hover:bg-gray-50'
                    } border-t border-b border-gray-200`}
                  >
                    Multi-Slice
                  </button>
                )}
                {has3DData && (
                  <button
                    type="button"
                    onClick={() => setViewMode('3d')}
                    className={`px-4 py-2 text-sm font-medium ${
                      viewMode === '3d'
                        ? 'bg-blue-600 text-white'
                        : 'bg-white text-gray-700 hover:bg-gray-50'
                    } border border-gray-200 rounded-r-lg`}
                  >
                    3D View
                  </button>
                )}
              </div>
            </div>
          )}
          
          {/* Visualization component based on selected view mode */}
          {viewMode === '3d' && has3DData ? (
            <Suspense fallback={
              <div className="bg-white rounded-lg shadow p-8 flex justify-center items-center">
                <LoadingSpinner />
                <span className="ml-3">Loading 3D visualization...</span>
              </div>
            }>
              <Medical3DViewer 
                volumeData={scan.volumeData || {}}
                dimensions={scan.dimensions || { width: 256, height: 256, depth: 128 }}
                findings={scan.findings?.map(f => ({
                  ...f,
                  // Generate fake 3D coordinates if real ones are missing
                  coordinates3D: f.coordinates3D || [
                    (f.coordinates?.[0] || 0) / 128 - 1, 
                    (f.coordinates?.[1] || 0) / 128 - 1,
                    Math.random() - 0.5
                  ]
                }))}
                scanType={scan.scanType}
              />
            </Suspense>
          ) : viewMode === 'slices' && hasMultipleSlices ? (
            <Suspense fallback={
              <div className="bg-white rounded-lg shadow p-8 flex justify-center items-center">
                <LoadingSpinner />
                <span className="ml-3">Loading multi-slice viewer...</span>
              </div>
            }>
              <MultiSliceViewer 
                slices={scan.slices || [scan.imageUrl]}
                findings={scan.findings || []}
                scanType={scan.scanType}
                viewPlane="axial"
              />
            </Suspense>
          ) : (
            <MedicalScanViewer 
              originalImage={scan.imageUrl}
              visualizationData={scan.visualizationUrl || scan.visualization ? 
                base64ToDataURL(scan.visualizationUrl || scan.visualization) : null}
              findings={scan.findings || []}
              scanType={scan.scanType === 'brain' ? 'brain' : 'lung'}
            />
          )}

          {/* Additional scan information */}
          <div className="bg-white rounded-lg shadow overflow-hidden">
            <div className="px-6 py-4 border-b border-gray-200">
              <h3 className="text-lg font-medium text-gray-900">Scan Details</h3>
            </div>
            <div className="p-6">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div>
                  <h4 className="font-medium mb-3">Scan Information</h4>
                  <ul className="space-y-2">
                    <li className="flex justify-between">
                      <span className="text-gray-600">Scan ID:</span>
                      <span className="font-medium">{scan.id || scanId}</span>
                    </li>
                    <li className="flex justify-between">
                      <span className="text-gray-600">Scan Type:</span>
                      <span className="font-medium">
                        {scan.scanType === 'brain' ? 'Brain MRI' : 
                         scan.scanType === 'lung' ? 'Lung CT' : scan.scanType}
                      </span>
                    </li>
                    <li className="flex justify-between">
                      <span className="text-gray-600">Date:</span>
                      <span className="font-medium">{new Date(scan.createdAt).toLocaleString()}</span>
                    </li>
                    <li className="flex justify-between">
                      <span className="text-gray-600">Processed Time:</span>
                      <span className="font-medium">
                        {scan.processingTime ? `${scan.processingTime.toFixed(2)} seconds` : 'N/A'}
                      </span>
                    </li>
                  </ul>
                </div>

                <div>
                  <h4 className="font-medium mb-3">Analysis Summary</h4>
                  {scan.findings && scan.findings.length > 0 ? (
                    <div>
                      <div className={`mb-4 p-3 rounded ${scan.findings.some(f => f.severity === 'high') 
                        ? 'bg-red-50 text-red-800' 
                        : 'bg-yellow-50 text-yellow-800'}`}>
                        <p className="font-medium">
                          {scan.findings.some(f => f.severity === 'high') 
                            ? 'Critical findings detected' 
                            : 'Findings detected'}
                        </p>
                        <p className="text-sm mt-1">
                          {scan.findings.length} {scan.findings.length === 1 ? 'finding' : 'findings'} identified
                        </p>
                      </div>
                      
                      {/* Severity distribution */}
                      <div className="mt-4">
                        <h5 className="text-sm font-medium mb-1">Findings by Severity</h5>
                        <div className="flex h-4 rounded overflow-hidden">
                          {(() => {
                            const severityCounts = {
                              high: scan.findings.filter(f => f.severity === 'high').length,
                              medium: scan.findings.filter(f => f.severity === 'medium').length,
                              low: scan.findings.filter(f => f.severity === 'low').length
                            };
                            const total = scan.findings.length;
                            
                            return (
                              <>
                                {severityCounts.high > 0 && (
                                  <div 
                                    className="bg-red-600" 
                                    style={{width: `${(severityCounts.high / total) * 100}%`}}
                                    title={`${severityCounts.high} high severity findings`}
                                  />
                                )}
                                {severityCounts.medium > 0 && (
                                  <div 
                                    className="bg-orange-500" 
                                    style={{width: `${(severityCounts.medium / total) * 100}%`}}
                                    title={`${severityCounts.medium} medium severity findings`}
                                  />
                                )}
                                {severityCounts.low > 0 && (
                                  <div 
                                    className="bg-yellow-500" 
                                    style={{width: `${(severityCounts.low / total) * 100}%`}}
                                    title={`${severityCounts.low} low severity findings`}
                                  />
                                )}
                              </>
                            );
                          })()}
                        </div>
                        <div className="flex text-xs mt-1 justify-between">
                          <span>
                            <span className="inline-block w-2 h-2 bg-red-600 mr-1"></span>
                            High
                          </span>
                          <span>
                            <span className="inline-block w-2 h-2 bg-orange-500 mr-1"></span>
                            Medium
                          </span>
                          <span>
                            <span className="inline-block w-2 h-2 bg-yellow-500 mr-1"></span>
                            Low
                          </span>
                        </div>
                      </div>
                    </div>
                  ) : (
                    <div className="bg-green-50 text-green-800 p-3 rounded">
                      <h4 className="font-medium">No anomalies detected</h4>
                      <p className="text-sm mt-1">
                        The AI analysis did not detect any significant findings in this scan.
                      </p>
                    </div>
                  )}
                </div>
              </div>

              <div className="mt-6 border-t pt-4">
                <h4 className="font-medium mb-2">Recommendations</h4>
                <p className="text-sm text-gray-700">
                  {scan.recommendations || 
                    'This analysis is provided as a decision support tool and should be reviewed by a qualified healthcare professional.'}
                </p>
              </div>
              
              <div className="mt-4 flex gap-2 justify-end">
                <button 
                  className="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700 flex items-center"
                  onClick={() => window.print()}
                >
                  <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4 mr-1" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 17h2a2 2 0 002-2v-4a2 2 0 00-2-2H5a2 2 0 00-2 2v4a2 2 0 002 2h2m2 4h6a2 2 0 002-2v-4a2 2 0 00-2-2H9a2 2 0 00-2 2v4a2 2 0 002 2zm8-12V5a2 2 0 00-2-2H9a2 2 0 00-2 2v4h10z" />
                  </svg>
                  Print Report
                </button>
                <button 
                  className="px-4 py-2 bg-gray-100 text-gray-800 rounded hover:bg-gray-200 flex items-center"
                  onClick={() => {
                    // In a real application, this would generate a PDF using a service
                    alert('PDF download functionality will be implemented');
                  }}
                >
                  <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4 mr-1" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3M3 17V7a2 2 0 012-2h6l2 2h6a2 2 0 012 2v8a2 2 0 01-2 2H5a2 2 0 01-2-2z" />
                  </svg>
                  Download PDF
                </button>
              </div>
            </div>
          </div>
        </div>
      ) : scan.status === 'processing' ? (
        <div className="bg-blue-50 text-blue-700 p-4 rounded flex items-center">
          <LoadingSpinner size="sm" />
          <span className="ml-3">Scan analysis in progress. This may take a few minutes...</span>
        </div>
      ) : (
        <div className="bg-yellow-50 text-yellow-700 p-4 rounded">
          <p>Scan uploaded but not yet processed. Status: {scan.status}</p>
        </div>
      )}
    </div>
  );
};

export default ScanResults;
