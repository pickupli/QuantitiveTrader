BEGIN
	DECLARE done INT DEFAULT FALSE ;
	DECLARE forum_id BIGINT;
	DECLARE a_count BIGINT DEFAULT 0;
	DECLARE t_count BIGINT DEFAULT 0;
	declare forum_ids cursor for SELECT ID_Forum FROM dongchang_forum;
	DECLARE CONTINUE HANDLER FOR NOT FOUND SET done = TRUE ;
	OPEN forum_ids;
	flag_loop:loop
		fetch forum_ids into forum_id;
		set a_count = (SELECT count(*) FROM dongchang_thread WHERE ID_Forum=forum_id AND status_thread=1);
		set t_count = (SELECT count(*) FROM dongchang_thread WHERE ID_Forum=forum_id);
		if( (select count(*) from dongchang_forum_thread_count WHERE uuid_forum_thread_count=forum_id)=0)
		then
			insert into dongchang_forum_thread_count (uuid_forum_thread_count,active_thread_count,total_thread_count) values(forum_id,a_count,t_count);
		ELSE
			update dongchang_forum_thread_count set active_thread_count = a_count ,total_thread_count= t_count WHERE uuid_forum_thread_count= forum_id;
		end if;
		IF done  THEN LEAVE flag_loop; END IF ;
	end loop;
	CLOSE forum_ids;
END