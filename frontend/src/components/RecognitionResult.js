import React from 'react';
import './RecognitionResult.css'; // Import the dedicated stylesheet

function RecognitionResult({ recognition }) {
  if (!recognition) {
    return null; // Don't render anything if there is no recognition
  }
  

  // Visitor check (registered by security guard)
  const isVisitor = recognition.status === 'VISITOR';

  // Determine if this is a success or failure case
  const isSuccess = recognition.status === 'TIME IN' || 
                    recognition.status === 'TIME OUT' || 
                    recognition.status === 'ALREADY COMPLETED' ||
                    recognition.status === 'SUCCESS' ||
                    isVisitor;
  const isPhoneDetected = recognition.status === 'FAIL_PHONE_DETECTED';
  const isFailed = recognition.status === 'FAILED' || 
                   recognition.failure_reason ||
                   isPhoneDetected;
  
  // Check if the image is the university logo (for failed scans with no person)
  const isLogoImage = recognition.image_path && recognition.image_path.includes('urioslogo.jpg');

  // Construct proper image URL
  const getImageUrl = () => {
    if (!recognition.image_path) return '';
    
    // If path already starts with /, use it directly
    if (recognition.image_path.startsWith('/')) {
      return `http://localhost:8000${recognition.image_path}`;
    }
    
    // If path starts with 'static/', add leading slash
    if (recognition.image_path.startsWith('static/')) {
      return `http://localhost:8000/${recognition.image_path}`;
    }
    
    // Otherwise, assume it's in static/images/
    return `http://localhost:8000/static/images/${recognition.image_path}`;
  };

  // Label shown in status banner
  const statusLabel = isVisitor
    ? 'VISITOR CHECK-IN'
    : isPhoneDetected
      ? 'PHONE DETECTED'
      : isSuccess
        ? 'SUCCESSFUL'
        : 'ACCESS DENIED';

  // Text shown inside the card
  const statusBodyText = isVisitor
    ? 'VISITOR REGISTERED'
    : isPhoneDetected
      ? 'PHONE / SCREEN BLOCKED'
      : isSuccess
        ? (recognition.status === 'ALREADY COMPLETED' ? 'ALREADY COMPLETED TODAY' : 'SUCCESS')
        : 'FAILED';

  return (
    <>
      <div className={`result-status ${isSuccess ? 'success' : isPhoneDetected ? 'phone-detected' : 'failed'}`}>
        {statusLabel}
      </div>
      <div className={`student-box ${isVisitor ? 'visitor-card' : ''}`}>
        {recognition.image_path ? (
          <img 
            src={getImageUrl()} 
            alt={isVisitor ? 'Visitor Photo' : 'Student Photo'}
            className={isLogoImage ? 'logo-placeholder' : ''}
            onError={(e) => {
              console.error('Failed to load image:', recognition.image_path);
              e.target.style.display = 'none';
            }}
          />
        ) : isPhoneDetected ? (
          <div className="phone-icon-placeholder">
            <svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="#f87171" strokeWidth="2">
              <rect x="5" y="2" width="14" height="20" rx="2" ry="2"/>
              <line x1="12" y1="18" x2="12.01" y2="18"/>
            </svg>
          </div>
        ) : null}
        <p className="name">{recognition.full_name}</p>
        <p className="department">{recognition.department}</p>
        <p className="id-no">ID No: {recognition.id_no}</p>
        <p className={`${isSuccess ? 'success-text' : 'failed-text'}`}>
          {statusBodyText}
        </p>
        {isFailed && recognition.failure_reason && (
          <p className="failure-reason">{recognition.failure_reason}</p>
        )}
        <p className="time">{recognition.log_time || new Date().toLocaleTimeString()}</p>
        {recognition.isRFIDMode && recognition.rfid_uid && (
          <div className="rfid-info">
            <p className="rfid-uid">RFID: {recognition.rfid_uid}</p>
            <p className="rfid-mode">RFID + Face Recognition</p>
          </div>
        )}
      </div>
    </>
  );
}

export default RecognitionResult;