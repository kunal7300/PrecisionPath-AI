import React, { useEffect, useRef, useState } from 'react';
import PropTypes from 'prop-types';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls';

/**
 * Medical3DViewer component for rendering 3D medical data visualizations
 * Uses Three.js for rendering volumetric data
 */
const Medical3DViewer = ({ 
  volumeData, 
  dimensions, 
  findings, 
  colorMap = 'viridis',
  threshold = 0.5
}) => {
  const containerRef = useRef(null);
  const rendererRef = useRef(null);
  const sceneRef = useRef(null);
  const cameraRef = useRef(null);
  const controlsRef = useRef(null);
  const volumeRef = useRef(null);
  
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);
  const [showFindings, setShowFindings] = useState(true);
  const [renderQuality, setRenderQuality] = useState('medium');
  
  useEffect(() => {
    // Initialize the 3D scene
    if (!containerRef.current) return;
    
    try {
      initScene();
      window.addEventListener('resize', handleResize);
      
      if (volumeData) {
        createVolumeRendering();
      }
    } catch (err) {
      console.error('Error initializing 3D viewer:', err);
      setError('Failed to initialize 3D viewer. Please check your browser compatibility.');
    }
    
    return () => {
      window.removeEventListener('resize', handleResize);
      cleanupScene();
    };
  }, []);
  
  useEffect(() => {
    if (volumeData && sceneRef.current) {
      try {
        createVolumeRendering();
      } catch (err) {
        console.error('Error loading volume data:', err);
        setError('Failed to load 3D data. The format may be unsupported.');
      }
    }
  }, [volumeData, dimensions, threshold, colorMap]);
  
  useEffect(() => {
    if (findings && showFindings && sceneRef.current) {
      try {
        renderFindings();
      } catch (err) {
        console.error('Error rendering findings:', err);
      }
    }
  }, [findings, showFindings]);
  
  useEffect(() => {
    if (rendererRef.current) {
      updateRenderQuality();
    }
  }, [renderQuality]);
  
  const initScene = () => {
    // Create scene
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0xf0f0f0);
    sceneRef.current = scene;
    
    // Create camera
    const aspectRatio = containerRef.current.clientWidth / containerRef.current.clientHeight;
    const camera = new THREE.PerspectiveCamera(45, aspectRatio, 0.1, 1000);
    camera.position.set(0, 0, 5);
    cameraRef.current = camera;
    
    // Create renderer
    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setSize(containerRef.current.clientWidth, containerRef.current.clientHeight);
    containerRef.current.appendChild(renderer.domElement);
    rendererRef.current = renderer;
    
    // Add orbit controls
    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.25;
    controlsRef.current = controls;
    
    // Add ambient light
    const ambientLight = new THREE.AmbientLight(0xffffff, 0.5);
    scene.add(ambientLight);
    
    // Add directional light
    const directionalLight = new THREE.DirectionalLight(0xffffff, 0.8);
    directionalLight.position.set(1, 1, 1);
    scene.add(directionalLight);
    
    // Add axes helper
    const axesHelper = new THREE.AxesHelper(2);
    scene.add(axesHelper);
    
    // Start animation loop
    animate();
  };
  
  const animate = () => {
    if (!rendererRef.current || !sceneRef.current || !cameraRef.current) return;
    
    requestAnimationFrame(animate);
    
    if (controlsRef.current) {
      controlsRef.current.update();
    }
    
    rendererRef.current.render(sceneRef.current, cameraRef.current);
  };
  
  const handleResize = () => {
    if (!containerRef.current || !rendererRef.current || !cameraRef.current) return;
    
    const width = containerRef.current.clientWidth;
    const height = containerRef.current.clientHeight;
    
    rendererRef.current.setSize(width, height);
    cameraRef.current.aspect = width / height;
    cameraRef.current.updateProjectionMatrix();
  };
  
  const cleanupScene = () => {
    if (rendererRef.current && rendererRef.current.domElement) {
      rendererRef.current.domElement.remove();
    }
    
    if (rendererRef.current) {
      rendererRef.current.dispose();
    }
    
    if (sceneRef.current) {
      // Dispose of all geometries and materials
      sceneRef.current.traverse((object) => {
        if (object.geometry) object.geometry.dispose();
        if (object.material) {
          if (Array.isArray(object.material)) {
            object.material.forEach(material => material.dispose());
          } else {
            object.material.dispose();
          }
        }
      });
    }
  };
  
  const createVolumeRendering = () => {
    // This is a placeholder for actual volume rendering implementation
    // In a real application, this would use Three.js volume rendering techniques
    // or a dedicated medical visualization library like AMI.js
    
    setIsLoading(true);
    
    if (volumeRef.current && sceneRef.current) {
      sceneRef.current.remove(volumeRef.current);
    }
    
    // For demo purposes, we'll create a cube to represent the volume
    const geometry = new THREE.BoxGeometry(2, 2, 2);
    const material = new THREE.MeshPhongMaterial({
      color: 0x88aaff,
      transparent: true,
      opacity: 0.6,
      wireframe: renderQuality === 'low'
    });
    
    const cube = new THREE.Mesh(geometry, material);
    sceneRef.current.add(cube);
    volumeRef.current = cube;
    
    setIsLoading(false);
  };
  
  const renderFindings = () => {
    // Remove existing findings markers
    sceneRef.current.traverse((object) => {
      if (object.userData && object.userData.isFinding) {
        sceneRef.current.remove(object);
      }
    });
    
    if (!showFindings || !findings || findings.length === 0) return;
    
    // Add markers for each finding
    findings.forEach((finding, index) => {
      if (!finding.coordinates3D) return;
      
      const [x, y, z] = finding.coordinates3D;
      
      // Create a sphere to mark the finding
      const geometry = new THREE.SphereGeometry(0.1, 16, 16);
      const material = new THREE.MeshBasicMaterial({ 
        color: getSeverityColor(finding.severity) 
      });
      
      const sphere = new THREE.Mesh(geometry, material);
      sphere.position.set(x, y, z);
      sphere.userData = { isFinding: true, findingIndex: index };
      
      sceneRef.current.add(sphere);
    });
  };
  
  const updateRenderQuality = () => {
    if (!volumeRef.current) return;
    
    // Update material based on quality setting
    if (volumeRef.current.material) {
      if (renderQuality === 'low') {
        volumeRef.current.material.wireframe = true;
      } else {
        volumeRef.current.material.wireframe = false;
        volumeRef.current.material.flatShading = renderQuality === 'medium';
      }
    }
  };
  
  // Helper function to get color based on severity
  const getSeverityColor = (severity) => {
    switch (severity) {
      case 'high':
        return 0xff0000; // Red
      case 'medium':
        return 0xff9900; // Orange
      case 'low':
        return 0xffcc00; // Yellow
      default:
        return 0x3366ff; // Blue
    }
  };
  
  return (
    <div className="bg-white rounded-lg shadow overflow-hidden">
      <div className="px-6 py-4 border-b border-gray-200 flex justify-between items-center">
        <h3 className="text-lg font-medium text-gray-900">3D Visualization</h3>
        
        <div className="flex space-x-4">
          <div className="flex items-center">
            <input
              type="checkbox"
              id="show-findings-3d"
              checked={showFindings}
              onChange={() => setShowFindings(!showFindings)}
              className="mr-2"
            />
            <label htmlFor="show-findings-3d" className="text-sm text-gray-700">
              Show Findings
            </label>
          </div>
          
          <select
            value={renderQuality}
            onChange={(e) => setRenderQuality(e.target.value)}
            className="text-sm border rounded p-1"
          >
            <option value="low">Low Quality</option>
            <option value="medium">Medium Quality</option>
            <option value="high">High Quality</option>
          </select>
        </div>
      </div>
      
      <div className="p-6">
        <div 
          ref={containerRef} 
          className="w-full relative"
          style={{ height: '500px' }}
        >
          {isLoading && (
            <div className="absolute inset-0 flex items-center justify-center bg-gray-100 bg-opacity-50 z-10">
              <div className="flex flex-col items-center">
                <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-blue-700"></div>
                <p className="mt-2 text-gray-700">Loading 3D visualization...</p>
              </div>
            </div>
          )}
          
          {error && (
            <div className="absolute inset-0 flex items-center justify-center bg-red-100 bg-opacity-30 z-10">
              <div className="bg-white p-4 rounded shadow max-w-md">
                <h3 className="text-lg font-bold text-red-600">Error</h3>
                <p className="text-gray-700">{error}</p>
              </div>
            </div>
          )}
        </div>
        
        <div className="mt-4 text-sm text-gray-500">
          <p>
            <strong>Navigation:</strong> Left-click and drag to rotate. Right-click and drag to pan. 
            Scroll to zoom in/out.
          </p>
          <p className="mt-1 italic">
            Note: This is a prototype 3D visualization. In a production environment, this would render
            actual volumetric data from CT/MRI scans.
          </p>
        </div>
      </div>
    </div>
  );
};

Medical3DViewer.propTypes = {
  volumeData: PropTypes.object, // Volumetric data for rendering
  dimensions: PropTypes.shape({
    width: PropTypes.number,
    height: PropTypes.number,
    depth: PropTypes.number
  }),
  findings: PropTypes.arrayOf(
    PropTypes.shape({
      coordinates3D: PropTypes.arrayOf(PropTypes.number),
      severity: PropTypes.string,
      type: PropTypes.string
    })
  ),
  colorMap: PropTypes.string,
  threshold: PropTypes.number
};

export default Medical3DViewer;
