import React from 'react';
import './StatCard.css';

function StatCard({ icon, title, value, type, active = false, onClick, filterKey }) {
  const iconClassName = `card-icon ${type}`;
  const isInteractive = typeof onClick === 'function';

  const handleKeyDown = (e) => {
    if (!isInteractive) return;
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      onClick(filterKey ?? type);
    }
  };

  const handleClick = () => {
    if (!isInteractive) return;
    onClick(filterKey ?? type);
  };

  const classNames = [
    'card',
    isInteractive ? 'card-interactive' : '',
    active ? 'card-active' : '',
    active ? `card-active-${type}` : '',
  ]
    .filter(Boolean)
    .join(' ');

  return (
    <div
      className={classNames}
      onClick={handleClick}
      onKeyDown={handleKeyDown}
      role={isInteractive ? 'button' : undefined}
      tabIndex={isInteractive ? 0 : undefined}
      aria-pressed={isInteractive ? active : undefined}
    >
      <div className={iconClassName}>
        <i className={`fas ${icon}`}></i>
      </div>
      <div className="text">
        <h3>{title}</h3>
        <p>{value}</p>
      </div>
      {active && <span className="card-active-indicator" aria-hidden="true" />}
    </div>
  );
}

export default StatCard;
