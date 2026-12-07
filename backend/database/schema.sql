-- AgriRent AI MySQL Database Schema
-- Run this script in MySQL 8.0+ to initialize the database tables.

CREATE DATABASE IF NOT EXISTS agrirent_ai
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE agrirent_ai;

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    phone VARCHAR(20) NULL,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('farmer', 'owner', 'admin') NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_users_role (role)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS farmer_profiles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    village VARCHAR(100) NULL,
    taluka VARCHAR(100) NULL,
    district VARCHAR(100) NULL,
    state VARCHAR(100) NULL,
    pin_code VARCHAR(10) NULL,
    farm_size_acres DOUBLE NULL,
    primary_crops VARCHAR(255) NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_farmer_district (district),
    CONSTRAINT fk_farmer_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS owner_profiles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    business_name VARCHAR(150) NULL,
    is_chc BOOLEAN NOT NULL DEFAULT FALSE,
    village VARCHAR(100) NULL,
    taluka VARCHAR(100) NULL,
    district VARCHAR(100) NULL,
    state VARCHAR(100) NULL,
    pin_code VARCHAR(10) NULL,
    address VARCHAR(255) NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_owner_district (district),
    CONSTRAINT fk_owner_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS equipment (
    id INT AUTO_INCREMENT PRIMARY KEY,
    owner_id INT NOT NULL,
    name VARCHAR(150) NOT NULL,
    category_group VARCHAR(80) NOT NULL DEFAULT 'Land Preparation',
    category VARCHAR(80) NOT NULL,
    subcategory VARCHAR(100) NULL,
    brand_model VARCHAR(150) NULL,
    `condition` VARCHAR(50) NOT NULL DEFAULT 'Good',
    description TEXT NOT NULL,
    image_url VARCHAR(500) NULL,
    rental_price_per_day DOUBLE NOT NULL,
    pricing_unit VARCHAR(30) NOT NULL DEFAULT 'per_day',
    security_deposit DOUBLE NULL,
    operator_available BOOLEAN NOT NULL DEFAULT FALSE,
    service_based BOOLEAN NOT NULL DEFAULT FALSE,
    min_land_size DOUBLE NOT NULL DEFAULT 0.5,
    max_land_capacity DOUBLE NOT NULL,
    capacity_unit VARCHAR(40) NOT NULL DEFAULT 'acres/day',
    horsepower INT NULL,
    tank_capacity_litres INT NULL,
    village VARCHAR(100) NOT NULL,
    taluka VARCHAR(100) NULL,
    district VARCHAR(100) NOT NULL,
    state VARCHAR(100) NOT NULL,
    pin_code VARCHAR(10) NULL,
    latitude DOUBLE NULL,
    longitude DOUBLE NULL,
    is_available BOOLEAN NOT NULL DEFAULT TRUE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    is_demo BOOLEAN NOT NULL DEFAULT FALSE,
    listing_status VARCHAR(30) NOT NULL DEFAULT 'unverified_owner',
    catalog_item_id INT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_equipment_owner (owner_id),
    INDEX idx_equipment_category (category),
    INDEX idx_equipment_location (district, state),
    INDEX idx_equipment_active_avail (is_active, is_available),
    CONSTRAINT ck_equipment_price_positive CHECK (rental_price_per_day > 0),
    CONSTRAINT ck_equipment_capacity_positive CHECK (max_land_capacity > 0),
    CONSTRAINT fk_equipment_owner FOREIGN KEY (owner_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS equipment_crop_compatibility (
    id INT AUTO_INCREMENT PRIMARY KEY,
    equipment_id INT NOT NULL,
    crop_name VARCHAR(80) NOT NULL,
    UNIQUE KEY uq_equipment_crop (equipment_id, crop_name),
    INDEX idx_crop_name (crop_name),
    CONSTRAINT fk_crop_equipment FOREIGN KEY (equipment_id) REFERENCES equipment(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS equipment_activity_compatibility (
    id INT AUTO_INCREMENT PRIMARY KEY,
    equipment_id INT NOT NULL,
    activity_name VARCHAR(80) NOT NULL,
    UNIQUE KEY uq_equipment_activity (equipment_id, activity_name),
    INDEX idx_activity_name (activity_name),
    CONSTRAINT fk_activity_equipment FOREIGN KEY (equipment_id) REFERENCES equipment(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS bookings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    equipment_id INT NOT NULL,
    farmer_id INT NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    total_days INT NOT NULL,
    daily_rate DOUBLE NOT NULL,
    total_cost DOUBLE NOT NULL,
    with_operator BOOLEAN NOT NULL DEFAULT FALSE,
    booking_type VARCHAR(30) NOT NULL DEFAULT 'rental',
    status ENUM('pending', 'approved', 'rejected', 'cancelled', 'completed') NOT NULL DEFAULT 'pending',
    notes TEXT NULL,
    owner_response_note TEXT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_bookings_equipment_dates (equipment_id, start_date, end_date),
    INDEX idx_bookings_farmer (farmer_id),
    INDEX idx_bookings_status (status),
    CONSTRAINT ck_booking_dates CHECK (end_date >= start_date),
    CONSTRAINT ck_booking_days_positive CHECK (total_days >= 1),
    CONSTRAINT ck_booking_cost_nonneg CHECK (total_cost >= 0),
    CONSTRAINT fk_booking_equipment FOREIGN KEY (equipment_id) REFERENCES equipment(id) ON DELETE CASCADE,
    CONSTRAINT fk_booking_farmer FOREIGN KEY (farmer_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS reviews (
    id INT AUTO_INCREMENT PRIMARY KEY,
    booking_id INT NOT NULL UNIQUE,
    equipment_id INT NOT NULL,
    farmer_id INT NOT NULL,
    rating INT NOT NULL,
    comment TEXT NOT NULL,
    is_visible BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_reviews_equipment (equipment_id),
    INDEX idx_reviews_farmer (farmer_id),
    CONSTRAINT ck_review_rating_range CHECK (rating >= 1 AND rating <= 5),
    CONSTRAINT fk_review_booking FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE CASCADE,
    CONSTRAINT fk_review_equipment FOREIGN KEY (equipment_id) REFERENCES equipment(id) ON DELETE CASCADE,
    CONSTRAINT fk_review_farmer FOREIGN KEY (farmer_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS saved_equipment (
    id INT AUTO_INCREMENT PRIMARY KEY,
    farmer_id INT NOT NULL,
    equipment_id INT NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_farmer_saved_equipment (farmer_id, equipment_id),
    CONSTRAINT fk_saved_farmer FOREIGN KEY (farmer_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_saved_equipment FOREIGN KEY (equipment_id) REFERENCES equipment(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS equipment_images (
    id INT AUTO_INCREMENT PRIMARY KEY,
    equipment_id INT NOT NULL,
    image_url VARCHAR(500) NOT NULL,
    sort_order INT NOT NULL DEFAULT 0,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_equipment_images_eq (equipment_id),
    CONSTRAINT fk_image_equipment FOREIGN KEY (equipment_id) REFERENCES equipment(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS equipment_categories (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    name_hi VARCHAR(150) NOT NULL,
    name_mr VARCHAR(150) NOT NULL,
    slug VARCHAR(100) NOT NULL UNIQUE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS equipment_subcategories (
    id INT AUTO_INCREMENT PRIMARY KEY,
    category_id INT NOT NULL,
    name VARCHAR(120) NOT NULL,
    name_hi VARCHAR(150) NOT NULL,
    name_mr VARCHAR(150) NOT NULL,
    UNIQUE KEY uq_cat_subcat (category_id, name),
    CONSTRAINT fk_subcat_cat FOREIGN KEY (category_id) REFERENCES equipment_categories(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS equipment_catalog (
    id INT AUTO_INCREMENT PRIMARY KEY,
    category_id INT NOT NULL,
    subcategory_id INT NOT NULL,
    name VARCHAR(180) NOT NULL,
    name_hi VARCHAR(220) NOT NULL,
    name_mr VARCHAR(220) NOT NULL,
    product_type VARCHAR(80) NOT NULL,
    brand VARCHAR(100) NOT NULL,
    model_variant VARCHAR(120) NOT NULL,
    power_rating VARCHAR(80) NULL,
    hp_numeric DOUBLE NULL,
    capacity VARCHAR(100) NULL,
    size_spec VARCHAR(100) NULL,
    specs_json TEXT NULL,
    farming_purpose TEXT NOT NULL,
    supported_crops VARCHAR(500) NOT NULL,
    suitable_activities VARCHAR(300) NOT NULL,
    search_synonyms TEXT NULL,
    source_attribution VARCHAR(255) NULL,
    reference_url VARCHAR(500) NULL,
    last_reviewed_at VARCHAR(30) NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_catalog_name_brand_variant (name, brand, model_variant),
    INDEX idx_catalog_hp (hp_numeric),
    CONSTRAINT fk_catalog_cat FOREIGN KEY (category_id) REFERENCES equipment_categories(id) ON DELETE CASCADE,
    CONSTRAINT fk_catalog_subcat FOREIGN KEY (subcategory_id) REFERENCES equipment_subcategories(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS equipment_images_map (
    id INT AUTO_INCREMENT PRIMARY KEY,
    product_id INT NOT NULL,
    image_path VARCHAR(500) NULL,
    image_source VARCHAR(255) NULL,
    image_license VARCHAR(120) NULL,
    image_type VARCHAR(40) NOT NULL DEFAULT 'category_fallback',
    is_primary BOOLEAN NOT NULL DEFAULT TRUE,
    alt_en VARCHAR(255) NULL,
    alt_hi VARCHAR(255) NULL,
    alt_mr VARCHAR(255) NULL,
    CONSTRAINT fk_imgmap_product FOREIGN KEY (product_id) REFERENCES equipment_catalog(id) ON DELETE CASCADE
) ENGINE=InnoDB;

