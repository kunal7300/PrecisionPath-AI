import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import Medical3DViewer from '../Medical3DViewer';

// Mock three.js
jest.mock('three', () => {
  return {
    Scene: jest.fn().mockImplementation(() => ({
      background: null,
      add: jest.fn(),
      remove: jest.fn(),
      traverse: jest.fn((callback) => {
        callback({ userData: {} });
      })
    })),
    PerspectiveCamera: jest.fn().mockImplementation(() => ({
      position: { set: jest.fn() },
      aspect: 1,
      updateProjectionMatrix: jest.fn()
    })),
    WebGLRenderer: jest.fn().mockImplementation(() => ({
      setSize: jest.fn(),
      domElement: document.createElement('canvas'),
      render: jest.fn(),
      dispose: jest.fn()
    })),
    AmbientLight: jest.fn().mockImplementation(() => ({})),
    DirectionalLight: jest.fn().mockImplementation(() => ({
      position: { set: jest.fn() }
    })),
    AxesHelper: jest.fn().mockImplementation(() => ({})),
    BoxGeometry: jest.fn(),
    SphereGeometry: jest.fn(),
    MeshPhongMaterial: jest.fn(),
    MeshBasicMaterial: jest.fn(),
    Mesh: jest.fn().mockImplementation(() => ({
      position: { set: jest.fn() },
      userData: {},
      material: {
        wireframe: false,
        flatShading: false
      }
    })),
    Color: jest.fn()
  };
});

// Mock OrbitControls
jest.mock('three/examples/jsm/controls/OrbitControls', () => {
  return {
    OrbitControls: jest.fn().mockImplementation(() => ({
      enableDamping: false,
      dampingFactor: 0,
      update: jest.fn()
    }))
  };
});

describe('Medical3DViewer', () => {
  const mockProps = {
    volumeData: {},
    dimensions: {
      width: 256,
      height: 256,
      depth: 128
    },
    findings: [
      {
        type: 'Brain Tumor',
        coordinates3D: [0.2, 0.3, 0.1],
        confidence: 92,
        severity: 'high'
      }
    ],
    scanType: 'brain',
    colorMap: 'viridis',
    threshold: 0.5
  };

  beforeEach(() => {
    // Mock requestAnimationFrame
    jest.spyOn(window, 'requestAnimationFrame').mockImplementation(callback => {
      callback();
      return 0;
    });
  });

  afterEach(() => {
    window.requestAnimationFrame.mockRestore();
  });

  it('renders without crashing', () => {
    render(<Medical3DViewer {...mockProps} />);
    expect(screen.getByText(/3D Visualization/i)).toBeInTheDocument();
  });

  it('shows findings toggle control', () => {
    render(<Medical3DViewer {...mockProps} />);
    expect(screen.getByLabelText(/Show Findings/i)).toBeInTheDocument();
  });

  it('shows render quality selector', () => {
    render(<Medical3DViewer {...mockProps} />);
    expect(screen.getByRole('combobox')).toBeInTheDocument();
    expect(screen.getByText(/Low Quality/i)).toBeInTheDocument();
  });

  it('changes render quality when selector is changed', () => {
    render(<Medical3DViewer {...mockProps} />);
    const qualitySelector = screen.getByRole('combobox');
    
    // Change to high quality
    fireEvent.change(qualitySelector, { target: { value: 'high' } });
    
    // Check if the selector value was updated
    expect(qualitySelector.value).toBe('high');
  });

  it('shows navigation instructions', () => {
    render(<Medical3DViewer {...mockProps} />);
    expect(screen.getByText(/Navigation:/i)).toBeInTheDocument();
    expect(screen.getByText(/Left-click and drag to rotate/i)).toBeInTheDocument();
  });
});
