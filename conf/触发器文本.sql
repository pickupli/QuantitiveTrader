DROP TRIGGER  if exists recount_forum_thread_count;
CREATE TRIGGER recount_forum_thread_count AFTER INSERT ON dongchang_thread FOR EACH ROW
BEGIN
	DECLARE done INT DEFAULT FALSE ;
	DECLARE forum_id BIGINT;
	DECLARE t_count BIGINT DEFAULT 0;
	declare forum_ids cursor for SELECT id_forum FROM dongchang_forum;
	DECLARE CONTINUE HANDLER FOR NOT FOUND SET done = TRUE ;
	OPEN forum_ids;
	flag_loop:loop
		fetch forum_ids into forum_id;
		set t_count =(SELECT count(*) FROM dongchang_thread WHERE ID_Forum=forum_id AND status_thread=1);
		if( (select count(*) from dongchang_forum_thread_count WHERE id_forum=forum_id)=0)
		then
			insert into dongchang_forum_thread_count (id_forum,active_thread_count) values(forum_id,t_count);
		ELSE
			update dongchang_forum_thread_count set active_thread_count = t_count WHERE id_forum = forum_id;
		end if;
		IF done THEN LEAVE flag_loop; END IF ;
	end loop;
	CLOSE forum_ids;
END