CREATE OR REPLACE FUNCTION validate_approval() RETURNS TRIGGER AS $$
BEGIN
 IF NEW.source != 'Imported' AND NOT EXISTS (
   SELECT 1 FROM operations WHERE key=NEW.receipt AND desk=NEW.desk AND id=NEW.id
   AND amount=NEW.amount AND approved IS NOT NULL AND state IN ('Approved','Shipment cancelled')
 ) THEN RAISE EXCEPTION 'Approval mismatch';
 END IF;
 RETURN NEW;
END;
$$ LANGUAGE plpgsql;
CREATE OR REPLACE TRIGGER require_approval BEFORE INSERT ON refunds
FOR EACH ROW EXECUTE FUNCTION validate_approval();
