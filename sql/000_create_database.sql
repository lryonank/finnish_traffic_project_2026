-- 000_create_database.sql
-- This creates the project database, separate from any other databases on the local MySQL server.

CREATE DATABASE IF NOT EXISTS afir_database -- creates database called afir_database if it does not exist
    CHARACTER SET utf8mb4 -- utf8mb4 is needed for Finnish characters (å, ä, ö) in station names.
    COLLATE utf8mb4_unicode_ci;

USE afir_database;