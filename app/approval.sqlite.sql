CREATE TRIGGER IF NOT EXISTS require_approval BEFORE INSERT ON refunds WHEN NEW.source != 'Imported'
BEGIN
 SELECT CASE WHEN NOT EXISTS(SELECT 1 FROM operations
 WHERE key=NEW.receipt AND desk=NEW.desk AND id=NEW.id AND amount=NEW.amount
 AND approved IS NOT NULL AND state IN ('Approved','Shipment cancelled'))
 THEN RAISE(ABORT, 'Approval mismatch') END;
END;
