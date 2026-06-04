import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import MedicalScanViewer from '../MedicalScanViewer';

// Mock canvas API
HTMLCanvasElement.prototype.getContext = jest.fn(() => {
  return {
    clearRect: jest.fn(),
    drawImage: jest.fn(),
    save: jest.fn(),
    translate: jest.fn(),
    scale: jest.fn(),
    restore: jest.fn(),
    beginPath: jest.fn(),
    arc: jest.fn(),
    lineWidth: 0,
    strokeStyle: '',
    stroke: jest.fn(),
    font: '',
    fillStyle: '',
    fillText: jest.fn()
  };
});

// Mock the image processing utilities
jest.mock('../../../utils/imageProcessing', () => ({
  histogramEqualization: jest.fn(() => Promise.resolve('mocked-enhanced-image')),
  applyWindowing: jest.fn(() => Promise.resolve('mocked-windowed-image')),
  edgeDetection: jest.fn(() => Promise.resolve('mocked-edge-image'))
}));

describe('MedicalScanViewer', () => {
  const mockProps = {
    originalImage: 'test-image-url.png',
    visualizationData: 'test-visualization-url.png',
    findings: [
      {
        type: 'Lung Nodule',
        coordinates: [100, 100],
        confidence: 85,
        severity: 'medium',
        description: 'Potential lung nodule detected'
      },
      {
        type: 'Lung Nodule',
        coordinates: [200, 150],
        confidence: 92,
        severity: 'high',
        description: 'Suspicious nodule detected'
      }
    ],
    scanType: 'lung'
  };

  it('renders without crashing', () => {
    render(<MedicalScanViewer {...mockProps} />);
    expect(screen.getByText(/Lung CT Analysis/i)).toBeInTheDocument();
  });

  it('shows AI visualization controls', () => {
    render(<MedicalScanViewer {...mockProps} />);
    expect(screen.getByLabelText(/Show AI Visualization/i)).toBeInTheDocument();
    expect(screen.getByText(/Overlay Opacity:/i)).toBeInTheDocument();
  });

  it('shows enhancement mode dropdown', () => {
    render(<MedicalScanViewer {...mockProps} />);
    expect(screen.getByLabelText(/Enhancement:/i)).toBeInTheDocument();
    expect(screen.getByRole('combobox')).toBeInTheDocument();
  });

  it('toggles enhancement controls when mode is changed', () => {
    render(<MedicalScanViewer {...mockProps} />);
    
    // Initially, window controls should not be visible
    expect(screen.queryByText(/Window Center/i)).not.toBeInTheDocument();
    
    // Select windowing enhancement mode
    fireEvent.change(screen.getByRole('combobox'), { target: { value: 'window' } });
    
    // Open enhancement controls
    const showControlsButton = screen.getByRole('button', { name: /svg/i }); // This might need adjustment based on your button labeling
    fireEvent.click(showControlsButton);
    
    // Now window controls should be visible
    expect(screen.getByText(/Window Center/i)).toBeInTheDocument();
    expect(screen.getByText(/Window Width/i)).toBeInTheDocument();
  });

  it('displays correct number of findings', () => {
    render(<MedicalScanViewer {...mockProps} />);
    expect(screen.getByText(/Detected Findings/i)).toBeInTheDocument();
    expect(screen.getAllByText(/Lung Nodule/i)).toHaveLength(2);
  });

  it('highlights selected finding', () => {
    render(<MedicalScanViewer {...mockProps} />);
    const findings = screen.getAllByText(/Lung Nodule/i);
    
    // Click on a finding
    fireEvent.click(findings[0]);
    
    // The finding should now be highlighted (we can check for the specific class)
    // This would depend on your actual implementation of highlighting
    const findingElement = findings[0].closest('div');
    expect(findingElement.className).toContain('border-blue-500');
    
    // Click again to deselect
    fireEvent.click(findings[0]);
    expect(findingElement.className).not.toContain('border-blue-500');
  });
});
